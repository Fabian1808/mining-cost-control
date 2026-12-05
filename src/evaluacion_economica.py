# -*- coding: utf-8 -*-
"""
evaluacion_economica.py – FASE 7
===============================
Evalúa los proyectos de mejora de UM-ANDINA:

    VAN (NPV), TIR (IRR), Payback, Índice de rentabilidad (PI),
    ahorro anual en US$/t, análisis de sensibilidad (tornado),
    simulación Monte Carlo (≥ 5,000 iteraciones) y priorización bajo
    restricción de CAPEX.

Ejecución:
    python -m src.evaluacion_economica
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

try:
    from src.utils import RUTA_PROCESSED, cargar_config, configurar_logging, guardar_parquet, leer_parquet
except ImportError:  # pragma: no cover
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from src.utils import RUTA_PROCESSED, cargar_config, configurar_logging, guardar_parquet, leer_parquet  # type: ignore

LOG = configurar_logging()


def _npv(tasa: float, flujos: np.ndarray, periodos: np.ndarray) -> float:
    return float(np.sum(flujos / (1 + tasa) ** (periodos / 12)))


def _irr(flujos: np.ndarray, periodos: np.ndarray) -> float:
    """TIR por bisección sobre una malla de tasas (robusta y sin dependencias extra)."""
    if not (np.any(flujos > 0) and np.any(flujos < 0)):
        return float("nan")
    grid = np.linspace(0.0, 5.0, 1001)
    valores = np.array([_npv(r, flujos, periodos) for r in grid])
    cambios = np.where(np.sign(valores[:-1]) != np.sign(valores[1:]))[0]
    if len(cambios) == 0:
        return float("nan")
    i = cambios[0]
    a, b = grid[i], grid[i + 1]
    fa = valores[i]
    for _ in range(80):
        m = (a + b) / 2
        fm = _npv(m, flujos, periodos)
        if abs(fm) < 1e-6:
            return float(m)
        if np.sign(fm) == np.sign(fa):
            a, fa = m, fm
        else:
            b = m
    return float((a + b) / 2)


def _payback(flujos: np.ndarray) -> float:
    """Payback en años, con interpolación dentro del mes de recuperación."""
    acum = np.cumsum(flujos)
    if acum[-1] < 0:
        return float("nan")
    idx = int(np.argmax(acum >= 0))
    if idx == 0:
        return 0.0
    anterior = acum[idx - 1]
    flujo = flujos[idx]
    if flujo == 0:
        return idx / 12
    return float((idx + abs(anterior) / flujo) / 12)


def _indice_rentabilidad(flujos: np.ndarray, periodos: np.ndarray, tasa: float) -> float:
    va_pos = float(np.sum(np.where(flujos > 0, flujos, 0) / (1 + tasa) ** (periodos / 12)))
    va_neg = float(np.sum(np.where(flujos < 0, flujos, 0) / (1 + tasa) ** (periodos / 12)))
    return va_pos / abs(va_neg) if va_neg else float("nan")


def _metricas_proyecto(df: pd.DataFrame, tasa: float, t_anual: float) -> dict[str, Any]:
    df = df.sort_values("periodo").reset_index(drop=True)
    flujos = df["flujo_neto_usd"].to_numpy(dtype=float)
    periodos = np.arange(len(flujos))
    van = _npv(tasa, flujos, periodos)
    tir = _irr(flujos, periodos)
    payback = _payback(flujos)
    pi = _indice_rentabilidad(flujos, periodos, tasa)
    ahorro_anual = float(df.groupby("anio")["ahorro_usd"].sum().max()) if "ahorro_usd" in df.columns else 0.0
    capex_total = float(df["capex_usd"].sum())
    return {
        "id_proyecto": df["id_proyecto"].iloc[0],
        "proyecto": df["proyecto"].iloc[0],
        "tipo": df["tipo"].iloc[0],
        "capex_total_usd": round(capex_total, 2),
        "ahorro_anual_usd": round(ahorro_anual, 2),
        "ahorro_anual_usd_t": round(ahorro_anual / t_anual, 4) if t_anual else np.nan,
        "van_usd": round(van, 2),
        "tir_pct": round(tir * 100, 2) if pd.notna(tir) else np.nan,
        "payback_anios": round(payback, 2) if pd.notna(payback) else np.nan,
        "indice_rentabilidad": round(pi, 3) if pd.notna(pi) else np.nan,
        "vida_util_anios": int(df["vida_util_anios"].iloc[0]),
        "inicio": df["periodo"].min(),
        "tasa_descuento": tasa,
        "van_positivo": bool(van > 0),
    }


def _sensibilidad(df: pd.DataFrame, base: dict[str, Any], cfg: dict[str, Any]) -> pd.DataFrame:
    """Tornado: impacto en VAN de tasa, ahorro, CAPEX y precio del metal."""
    df = df.sort_values("periodo").reset_index(drop=True)
    periodos = np.arange(len(df))
    ahorro = df["ahorro_usd"].to_numpy(dtype=float)
    opex = df["opex_usd"].to_numpy(dtype=float)
    capex = df["capex_usd"].to_numpy(dtype=float)
    tasa = float(cfg["evaluacion"]["tasa_descuento"])
    s_tasa = float(cfg["evaluacion"]["sensibilidad_tasa_pct"])
    s_ahorro = float(cfg["evaluacion"]["sensibilidad_ahorro_pct"])
    s_capex = float(cfg["evaluacion"]["sensibilidad_capex_pct"])
    s_precio = float(cfg["evaluacion"]["sensibilidad_precio_metal_pct"])

    def van_con(t: float, fa: float, fc: float, fm: float) -> float:
        flujos = ahorro * fa * fm - opex - capex * fc
        return _npv(t, flujos, periodos)

    escenarios = {
        "Tasa de descuento": (van_con(tasa - s_tasa, 1, 1, 1), van_con(tasa + s_tasa, 1, 1, 1)),
        "Ahorro esperado": (van_con(tasa, 1 - s_ahorro, 1, 1), van_con(tasa, 1 + s_ahorro, 1, 1)),
        "CAPEX": (van_con(tasa, 1, 1 + s_capex, 1), van_con(tasa, 1, 1 - s_capex, 1)),
        "Precio del metal": (van_con(tasa, 1, 1, 1 - s_precio), van_con(tasa, 1, 1, 1 + s_precio)),
    }
    filas = []
    for variable, (v_bajo, v_alto) in escenarios.items():
        filas.append({
            "proyecto": base["proyecto"],
            "variable": variable,
            "van_bajo_usd": round(v_bajo, 2),
            "van_alto_usd": round(v_alto, 2),
            "impacto_usd": round(abs(v_alto - v_bajo), 2),
            "van_base_usd": base["van_usd"],
        })
    return pd.DataFrame(filas).sort_values("impacto_usd", ascending=False).reset_index(drop=True)


def _montecarlo(df: pd.DataFrame, cfg: dict[str, Any], rng: np.random.Generator) -> pd.DataFrame:
    """Simulación Monte Carlo del VAN con incertidumbre en ahorro, CAPEX y tasa."""
    df = df.sort_values("periodo").reset_index(drop=True)
    periodos = np.arange(len(df))[None, :]
    ahorro = df["ahorro_usd"].to_numpy(dtype=float)[None, :]
    opex = df["opex_usd"].to_numpy(dtype=float)[None, :]
    capex = df["capex_usd"].to_numpy(dtype=float)[None, :]
    n = int(cfg["evaluacion"]["iteraciones_montecarlo"])
    base_r = float(cfg["evaluacion"]["tasa_descuento"])
    fa = np.clip(rng.normal(1.0, 0.18, n), 0.40, 1.80)[:, None]
    fc = np.clip(rng.normal(1.0, 0.10, n), 0.80, 1.50)[:, None]
    r = np.clip(rng.normal(base_r, 0.02, n), 0.04, 0.30)[:, None]
    flujos = ahorro * fa - opex - capex * fc
    van = (flujos / (1 + r) ** (periodos / 12)).sum(axis=1)
    return pd.DataFrame({
        "proyecto": df["proyecto"].iloc[0],
        "iteracion": np.arange(1, n + 1),
        "van_usd": np.round(van, 2),
        "factor_ahorro": np.round(fa[:, 0], 4),
        "factor_capex": np.round(fc[:, 0], 4),
        "tasa_descuento": np.round(r[:, 0], 4),
    })


def _priorizar(resumen: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    """Prioriza proyectos por índice de rentabilidad bajo restricción de CAPEX."""
    presupuesto = float(cfg["evaluacion"]["capex_disponible_usd"])
    ordenado = resumen.sort_values("indice_rentabilidad", ascending=False).copy()
    ordenado["seleccionado"] = False
    ordenado["capex_acumulado"] = 0.0
    acumulado = 0.0
    for idx, row in ordenado.iterrows():
        # Solo se priorizan proyectos con VAN positivo (PI > 1) y que quepan en el CAPEX
        if row["indice_rentabilidad"] > 1 and acumulado + row["capex_total_usd"] <= presupuesto:
            ordenado.loc[idx, "seleccionado"] = True
            acumulado += row["capex_total_usd"]
        ordenado.loc[idx, "capex_acumulado"] = acumulado
    ordenado["prioridad"] = np.arange(1, len(ordenado) + 1)
    return ordenado.sort_values("prioridad").reset_index(drop=True)


def ejecutar(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    if cfg is None:
        cfg = cargar_config()
    rng = np.random.default_rng(int(cfg["semilla"]))
    flujos = leer_parquet("fact_proyectos_inversion")
    produccion = leer_parquet("fact_produccion_mensual")
    t_anual = float(produccion[produccion["anio"] == 2027]["t_tratadas_plan"].sum())
    if t_anual <= 0:
        t_anual = float(produccion[produccion["anio"] == 2026]["t_tratadas_plan"].sum())
    tasa = float(cfg["evaluacion"]["tasa_descuento"])

    filas: list[dict[str, Any]] = []
    sensibilidades: list[pd.DataFrame] = []
    simulaciones: list[pd.DataFrame] = []
    for proyecto, g in flujos.groupby("proyecto"):
        LOG.info("Evaluando %s...", proyecto)
        met = _metricas_proyecto(g, tasa, t_anual)
        filas.append(met)
        sensibilidades.append(_sensibilidad(g, met, cfg))
        simulaciones.append(_montecarlo(g, cfg, rng))

    resumen = pd.DataFrame(filas)
    resumen = _priorizar(resumen, cfg)
    sens = pd.concat(sensibilidades, ignore_index=True)
    mc = pd.concat(simulaciones, ignore_index=True)

    # Estadísticos Monte Carlo
    mc_stats = (
        mc.groupby("proyecto")["van_usd"]
        .agg(
            mc_media="mean",
            mc_p10=lambda s: s.quantile(0.10),
            mc_p50=lambda s: s.quantile(0.50),
            mc_p90=lambda s: s.quantile(0.90),
            mc_prob_van_positivo=lambda s: (s > 0).mean(),
        )
        .reset_index()
    )
    resumen = resumen.merge(mc_stats, on="proyecto", how="left")
    resumen["mc_prob_van_positivo"] = resumen["mc_prob_van_positivo"].round(4)

    guardar_parquet(flujos, "evaluacion_flujos", RUTA_PROCESSED)
    guardar_parquet(resumen, "evaluacion_proyectos", RUTA_PROCESSED)
    guardar_parquet(sens, "evaluacion_sensibilidad", RUTA_PROCESSED)
    guardar_parquet(mc, "evaluacion_montecarlo", RUTA_PROCESSED)

    seleccionados = resumen[resumen["seleccionado"]]
    resumen_json = {
        "tasa_descuento": tasa,
        "iteraciones_montecarlo": int(cfg["evaluacion"]["iteraciones_montecarlo"]),
        "capex_disponible": float(cfg["evaluacion"]["capex_disponible_usd"]),
        "t_anual_plan": round(t_anual, 1),
        "proyectos_evaluados": int(len(resumen)),
        "proyectos_seleccionados": seleccionados["proyecto"].tolist(),
        "capex_seleccionado": round(float(seleccionados["capex_total_usd"].sum()), 2),
        "van_seleccionado": round(float(seleccionados["van_usd"].sum()), 2),
        "mejor_proyecto": str(resumen.sort_values("van_usd", ascending=False).iloc[0]["proyecto"]),
        "resumen": resumen[["proyecto", "capex_total_usd", "ahorro_anual_usd", "van_usd", "tir_pct", "payback_anios", "indice_rentabilidad", "seleccionado", "mc_prob_van_positivo"]].to_dict(orient="records"),
    }
    with open(RUTA_PROCESSED / "evaluacion_resumen.json", "w", encoding="utf-8") as f:
        json.dump(resumen_json, f, ensure_ascii=False, indent=2, default=str)
    return resumen_json


def main() -> None:
    resumen = ejecutar()
    print(json.dumps(resumen, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
