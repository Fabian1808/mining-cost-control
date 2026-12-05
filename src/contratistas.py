# -*- coding: utf-8 -*-
"""
contratistas.py – FASE 6
========================
Valorización mensual de contratistas mineros:

    Valorizado = metrado ejecutado × precio unitario + adicionales + reajustes
    Neto       = Valorizado − penalidades − retenciones

Compara valorizado vs presupuestado (contractual) vs ejecutado en SAP, detecta
provisiones pendientes y genera ranking/KPIs por especialidad y frente.

Ejecución:
    python -m src.contratistas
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

UNIDAD_KPI = {
    "Desarrollo": ("US$/m avanzado", "m"),
    "Sostenimiento": ("US$/m2 sostenido", "m2"),
    "Perforación diamantina": ("US$/m perforado", "m"),
    "Transporte": ("US$/t transportada", "t"),
    "Voladura": ("US$/t volada", "t"),
    "Relleno": ("US$/m3 rellenado", "m3"),
    "Servicios generales": ("US$/mes", "mes"),
}


def _valorizacion_enriquecida(cfg: dict[str, Any]) -> pd.DataFrame:
    """Agrega reajustes, presupuesto contractual y ejecutado SAP."""
    val = leer_parquet("fact_valorizacion_contratista")
    val = val.copy()

    # Reajuste por inflación pactada (estimado; en un contrato real viene del índice)
    val["reajustes"] = np.where(val["periodo"] >= "2025-01", (val["monto_bruto"] * 0.012).round(2), 0.0)
    val["monto_valorizado"] = (val["monto_bruto"] + val["adicionales"] + val["reajustes"]).round(2)
    val["monto_neto_calculado"] = (val["monto_valorizado"] - val["penalidades"] - val["retencion"]).round(2)

    # Presupuesto contractual mensual: metrado contractual × PU × avance esperado
    val["monto_presupuestado"] = (
        val["metrado_contractual"] * val["precio_unitario"] * cfg["valorizacion"]["avance_esperado_mensual_pct"]
    ).round(2)

    # Ejecutado SAP (real) por contratista y periodo
    real = leer_parquet("fact_real_diario")
    ejec = (
        real[(real["categoria"] == "Contratistas") & (real["id_contratista"].notna())]
        .groupby(["periodo", "id_contratista"], as_index=False)["monto_usd"].sum()
        .rename(columns={"monto_usd": "monto_ejecutado_sap"})
    )
    val = val.merge(ejec, on=["periodo", "id_contratista"], how="left")
    val["monto_ejecutado_sap"] = val["monto_ejecutado_sap"].fillna(0.0)
    # El ejecutado SAP está a nivel contratista-periodo; se reparte entre las
    # partidas según su peso en el monto bruto para no duplicarlo al agregar.
    peso = val.groupby(["periodo", "id_contratista"])["monto_bruto"].transform(
        lambda s: s / s.sum() if s.sum() > 0 else 0.0
    )
    val["monto_ejecutado_sap"] = (val["monto_ejecutado_sap"] * peso).round(2)

    val["diferencia_vs_ppto"] = val["monto_valorizado"] - val["monto_presupuestado"]
    val["diferencia_vs_ppto_pct"] = val["diferencia_vs_ppto"] / val["monto_presupuestado"].replace(0, np.nan)
    val["diferencia_vs_sap"] = val["monto_valorizado"] - val["monto_ejecutado_sap"]
    val["provision_pendiente"] = np.where(
        (val["monto_ejecutado_sap"] > 0) & (val["monto_valorizado"] > val["monto_ejecutado_sap"]),
        val["monto_valorizado"] - val["monto_ejecutado_sap"],
        0.0,
    )
    return val


def valorizacion_mensual(cfg: dict[str, Any] | None = None) -> pd.DataFrame:
    """Valorización mensual por contratista con todos los conceptos."""
    if cfg is None:
        cfg = cargar_config()
    val = _valorizacion_enriquecida(cfg)
    mensual = (
        val.groupby(["periodo", "anio", "mes", "id_contratista", "contratista", "especialidad"], as_index=False)
        .agg(
            metrado=("metrado", "sum"),
            monto_bruto=("monto_bruto", "sum"),
            adicionales=("adicionales", "sum"),
            reajustes=("reajustes", "sum"),
            penalidades=("penalidades", "sum"),
            retencion=("retencion", "sum"),
            monto_valorizado=("monto_valorizado", "sum"),
            monto_neto=("monto_neto_calculado", "sum"),
            monto_presupuestado=("monto_presupuestado", "sum"),
            monto_ejecutado_sap=("monto_ejecutado_sap", "sum"),
            provision_pendiente=("provision_pendiente", "sum"),
            avance_pct=("avance_pct", "mean"),
            n_partidas=("partida", "nunique"),
        )
    )
    mensual["diferencia_vs_ppto"] = mensual["monto_valorizado"] - mensual["monto_presupuestado"]
    mensual["diferencia_vs_ppto_pct"] = mensual["diferencia_vs_ppto"] / mensual["monto_presupuestado"].replace(0, np.nan)
    mensual["diferencia_vs_sap"] = mensual["monto_valorizado"] - mensual["monto_ejecutado_sap"]
    mensual["ratio_ejecucion"] = mensual["monto_ejecutado_sap"] / mensual["monto_valorizado"].replace(0, np.nan)
    return mensual.sort_values(["periodo", "contratista"]).reset_index(drop=True)


def ranking_contratistas(mensual: pd.DataFrame) -> pd.DataFrame:
    """Ranking acumulado por contratista: costo, avance, desvío y penalidades."""
    rank = (
        mensual.groupby(["id_contratista", "contratista", "especialidad"], as_index=False)
        .agg(
            monto_valorizado=("monto_valorizado", "sum"),
            monto_neto=("monto_neto", "sum"),
            monto_presupuestado=("monto_presupuestado", "sum"),
            monto_ejecutado_sap=("monto_ejecutado_sap", "sum"),
            penalidades=("penalidades", "sum"),
            retencion=("retencion", "sum"),
            provision_pendiente=("provision_pendiente", "sum"),
            avance_promedio=("avance_pct", "mean"),
            metrado_total=("metrado", "sum"),
            meses=("periodo", "nunique"),
        )
    )
    rank["desvio_vs_ppto_pct"] = rank["monto_valorizado"] / rank["monto_presupuestado"].replace(0, np.nan) - 1
    rank["desvio_vs_sap_pct"] = rank["monto_valorizado"] / rank["monto_ejecutado_sap"].replace(0, np.nan) - 1
    rank["costo_unitario_prom"] = rank["monto_valorizado"] / rank["metrado_total"].replace(0, np.nan)
    rank["ranking_costo"] = rank["monto_valorizado"].rank(ascending=False, method="dense").astype(int)
    rank["ranking_desvio"] = rank["desvio_vs_ppto_pct"].rank(ascending=False, method="dense").astype(int)
    return rank.sort_values("monto_valorizado", ascending=False).reset_index(drop=True)


def kpis_contratistas(mensual: pd.DataFrame, cfg: dict[str, Any] | None = None) -> pd.DataFrame:
    """KPIs de costo unitario por especialidad, usando solo partidas de la unidad correcta."""
    if cfg is None:
        cfg = cargar_config()
    val = _valorizacion_enriquecida(cfg)
    filas: list[dict[str, Any]] = []
    for especialidad, (kpi, unidad) in UNIDAD_KPI.items():
        sub = val[(val["especialidad"] == especialidad) & (val["unidad"] == unidad)]
        if sub.empty:
            continue
        for periodo, g in sub.groupby("periodo"):
            metrado = float(g["metrado"].sum())
            valor = float(g["monto_valorizado"].sum())
            filas.append({
                "periodo": periodo,
                "especialidad": especialidad,
                "kpi": kpi,
                "unidad": unidad,
                "metrado": round(metrado, 2),
                "monto_valorizado": round(valor, 2),
                "costo_unitario": round(valor / metrado, 2) if metrado else np.nan,
                "avance_promedio": round(float(g["avance_pct"].mean()), 4),
                "penalidades": round(float(g["penalidades"].sum()), 2),
                "contratistas_activos": int(g["id_contratista"].nunique()),
            })
    out = pd.DataFrame(filas)
    if out.empty:
        return out
    # Resumen acumulado por especialidad
    resumen = (
        out.groupby(["especialidad", "kpi", "unidad"], as_index=False)
        .agg(metrado=("metrado", "sum"), monto_valorizado=("monto_valorizado", "sum"), penalidades=("penalidades", "sum"))
    )
    resumen["costo_unitario"] = resumen["monto_valorizado"] / resumen["metrado"].replace(0, np.nan)
    resumen["avance_promedio"] = np.nan
    resumen["contratistas_activos"] = np.nan
    resumen["periodo"] = "ACUMULADO"
    return pd.concat([out, resumen[out.columns]], ignore_index=True)


def ejecutar(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    if cfg is None:
        cfg = cargar_config()
    LOG.info("Construyendo valorización de contratistas...")
    mensual = valorizacion_mensual(cfg)
    ranking = ranking_contratistas(mensual)
    kpis = kpis_contratistas(mensual, cfg)

    guardar_parquet(mensual, "contratistas_valorizacion", RUTA_PROCESSED)
    guardar_parquet(ranking, "contratistas_ranking", RUTA_PROCESSED)
    guardar_parquet(kpis, "contratistas_kpis", RUTA_PROCESSED)

    ultimo = mensual["periodo"].max()
    ult = mensual[mensual["periodo"] == ultimo]
    resumen = {
        "periodo_ultimo": ultimo,
        "contratistas": int(mensual["id_contratista"].nunique()),
        "valorizado_total": round(float(mensual["monto_valorizado"].sum()), 2),
        "neto_total": round(float(mensual["monto_neto"].sum()), 2),
        "penalidades_total": round(float(mensual["penalidades"].sum()), 2),
        "retenciones_total": round(float(mensual["retencion"].sum()), 2),
        "provision_pendiente": round(float(mensual["provision_pendiente"].sum()), 2),
        "desvio_vs_ppto_pct": round(float(mensual["diferencia_vs_ppto"].sum() / mensual["monto_presupuestado"].sum()), 4),
        "top3": ranking.head(3)[["contratista", "especialidad", "monto_valorizado", "desvio_vs_ppto_pct"]].to_dict(orient="records"),
        "ultimo_mes_valorizado": round(float(ult["monto_valorizado"].sum()), 2) if len(ult) else 0.0,
        "ultimo_mes_penalidades": round(float(ult["penalidades"].sum()), 2) if len(ult) else 0.0,
    }
    with open(RUTA_PROCESSED / "contratistas_resumen.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)
    return resumen


def main() -> None:
    resumen = ejecutar()
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
