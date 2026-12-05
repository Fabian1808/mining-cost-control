# -*- coding: utf-8 -*-
"""
forecast.py – FASE 4
====================
Pronóstico mensual de costos con cuatro métodos, backtesting y bandas de
incertidumbre:

    1. run_rate_3m            promedio de los últimos 3 meses
    2. presupuesto_restante   presupuesto del mes × desempeño YTD
    3. driver_based           regresión costo ~ producción + tendencia + estacionalidad
    4. holt_winters           suavizamiento exponencial Holt-Winters (ETS)

Genera:
    data/processed/forecast_serie_2026.parquet
    data/processed/forecast_comparacion_metodos_2026.parquet
    data/processed/forecast_backtesting.parquet
    data/processed/forecast_metricas.parquet
    data/processed/forecast_cierre_2026.json

Ejecución:
    python -m src.forecast
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from statsmodels.tsa.holtwinters import ExponentialSmoothing

try:
    from src.utils import RUTA_PROCESSED, configurar_logging, guardar_parquet, leer_parquet
except ImportError:  # pragma: no cover
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from src.utils import RUTA_PROCESSED, configurar_logging, guardar_parquet, leer_parquet  # type: ignore

warnings.filterwarnings("ignore")
LOG = configurar_logging()

METODOS = ["run_rate_3m", "presupuesto_restante", "driver_based", "holt_winters"]
NOMBRE_METODO = {
    "run_rate_3m": "Run-rate 3 meses",
    "presupuesto_restante": "Presupuesto remanente ajustado",
    "driver_based": "Driver-based (regresión)",
    "holt_winters": "Holt-Winters / ETS",
}


# ---------------------------------------------------------------------------
# Preparación de series
# ---------------------------------------------------------------------------
def preparar_series() -> tuple[dict[str, pd.DataFrame], list[pd.Timestamp], dict[str, pd.Series]]:
    """Construye matrices mensuales (categoría × mes) de costo, presupuesto y drivers."""
    cubo = leer_parquet("cubo_costos", RUTA_PROCESSED)
    produccion = leer_parquet("fact_produccion_mensual")

    # Índice mensual completo 2023-01 a 2026-12
    meses = pd.date_range("2023-01-01", "2026-12-01", freq="MS")
    categorias = sorted(cubo["categoria"].dropna().unique().tolist())

    real = cubo[cubo["es_mes_cerrado"]].copy()
    real["fecha"] = pd.to_datetime(real["periodo"] + "-01")
    costo = (
        real.pivot_table(index="fecha", columns="categoria", values="monto_real", aggfunc="sum")
        .reindex(index=meses, columns=categorias)
    )

    ppto = cubo[cubo["monto_presupuesto_vigente"] != 0].copy()
    ppto["fecha"] = pd.to_datetime(ppto["periodo"] + "-01")
    presupuesto = (
        ppto.pivot_table(index="fecha", columns="categoria", values="monto_presupuesto_vigente", aggfunc="sum")
        .reindex(index=meses, columns=categorias)
    )

    prod = produccion.copy()
    prod["fecha"] = pd.to_datetime(prod["periodo"] + "-01")
    drivers = {
        "t_tratadas": prod.set_index("fecha")["t_tratadas"].reindex(meses),
        "metros_avance": prod.set_index("fecha")["metros_avance"].reindex(meses),
        "m3_relleno": prod.set_index("fecha")["m3_relleno"].reindex(meses),
    }
    return {"costo": costo, "presupuesto": presupuesto}, meses, drivers


# ---------------------------------------------------------------------------
# Métodos de pronóstico
# ---------------------------------------------------------------------------
def _run_rate(train: pd.Series) -> float:
    if train.empty:
        return 0.0
    return float(train.tail(3).mean())


def _presupuesto_restante(categoria: str, cutoff: pd.Timestamp, series: dict[str, pd.DataFrame]) -> float:
    costo = series["costo"][categoria]
    ppto = series["presupuesto"][categoria]
    anio = cutoff.year
    real_ytd = float(costo.loc[(costo.index.year == anio) & (costo.index <= cutoff)].sum())
    ppto_ytd = float(ppto.loc[(ppto.index.year == anio) & (ppto.index <= cutoff)].sum())
    desempeno = real_ytd / ppto_ytd if ppto_ytd > 0 else 1.0
    target = cutoff + pd.offsets.MonthBegin(1)
    base = float(ppto.get(target, np.nan))
    if pd.isna(base) or base <= 0:
        return _run_rate(costo.loc[:cutoff].dropna())
    return base * desempeno


def _driver_based(categoria: str, cutoff: pd.Timestamp, target: pd.Timestamp, series: dict[str, pd.DataFrame], drivers: dict[str, pd.Series]) -> float:
    costo = series["costo"][categoria].loc[:cutoff].dropna()
    if len(costo) < 8:
        return _run_rate(costo)
    idx = costo.index
    t = drivers["t_tratadas"].reindex(idx).astype(float)
    if t.isna().any():
        return _run_rate(costo)
    # variables: driver, tendencia, seno/coseno estacional
    X = np.column_stack([
        t.to_numpy(),
        np.arange(len(idx)),
        np.sin(2 * np.pi * idx.month.to_numpy() / 12),
        np.cos(2 * np.pi * idx.month.to_numpy() / 12),
    ])
    model = LinearRegression().fit(X, costo.to_numpy())
    t_target = float(drivers["t_tratadas"].get(target, np.nan))
    if pd.isna(t_target):
        t_target = float(t.tail(3).mean())
    x_target = np.array([[t_target, len(idx), np.sin(2 * np.pi * target.month / 12), np.cos(2 * np.pi * target.month / 12)]])
    return float(max(0.0, model.predict(x_target)[0]))


def _holt_winters(train: pd.Series, pasos: int = 1) -> float | np.ndarray:
    train = train.dropna()
    if len(train) < 6:
        val = _run_rate(train)
        return val if pasos == 1 else np.repeat(val, pasos)
    try:
        if len(train) >= 24:
            modelo = ExponentialSmoothing(train, trend="add", seasonal="add", seasonal_periods=12, initialization_method="estimated")
        else:
            modelo = ExponentialSmoothing(train, trend="add", seasonal=None, initialization_method="estimated")
        ajuste = modelo.fit(optimized=True)
        pred = ajuste.forecast(pasos)
        if pasos == 1:
            return float(max(0.0, float(pred.iloc[0])))
        return np.maximum(0.0, pred.to_numpy())
    except Exception:
        val = _run_rate(train)
        return val if pasos == 1 else np.repeat(val, pasos)


def pronosticar(categoria: str, cutoff: pd.Timestamp, target: pd.Timestamp, metodo: str, series: dict[str, pd.DataFrame], drivers: dict[str, pd.Series]) -> float:
    costo = series["costo"][categoria].loc[:cutoff].dropna()
    if metodo == "run_rate_3m":
        return _run_rate(costo)
    if metodo == "presupuesto_restante":
        return _presupuesto_restante(categoria, cutoff, series)
    if metodo == "driver_based":
        return _driver_based(categoria, cutoff, target, series, drivers)
    if metodo == "holt_winters":
        val = _holt_winters(costo, 1)
        return float(val)
    raise ValueError(f"Método desconocido: {metodo}")


# ---------------------------------------------------------------------------
# Backtesting
# ---------------------------------------------------------------------------
def backtesting(series: dict[str, pd.DataFrame], meses: list[pd.Timestamp], drivers: dict[str, pd.Series]) -> pd.DataFrame:
    """Pronostica meses ya cerrados con cada método y compara contra el real."""
    filas: list[dict[str, Any]] = []
    categorias = series["costo"].columns
    bloques = [(2025, range(3, 12)), (2026, range(3, 10))]  # cutoff -> target cutoff+1
    for anio, cutoffs in bloques:
        for categoria in categorias:
            real = series["costo"][categoria]
            if real.dropna().empty:
                continue
            for cutoff_mes in cutoffs:
                cutoff = pd.Timestamp(anio, cutoff_mes, 1)
                target = cutoff + pd.offsets.MonthBegin(1)
                if target not in real.index or pd.isna(real.get(target)):
                    continue
                valor_real = float(real.loc[target])
                if valor_real <= 0:
                    continue
                for metodo in METODOS:
                    pred = pronosticar(categoria, cutoff, target, metodo, series, drivers)
                    filas.append({
                        "anio": target.year,
                        "mes": target.month,
                        "fecha": target,
                        "categoria": categoria,
                        "metodo": metodo,
                        "real": valor_real,
                        "pronostico": round(float(pred), 2),
                        "error": round(float(pred) - valor_real, 2),
                        "error_abs": round(abs(float(pred) - valor_real), 2),
                        "error_pct": abs(float(pred) - valor_real) / valor_real,
                    })
    return pd.DataFrame(filas)


def calcular_metricas(bt: pd.DataFrame) -> pd.DataFrame:
    """Calcula MAPE, RMSE, sesgo y WAPE por método y categoría."""
    filas: list[dict[str, Any]] = []
    for (categoria, metodo), g in bt.groupby(["categoria", "metodo"]):
        mape = float(g["error_pct"].mean())
        rmse = float(np.sqrt(np.mean(g["error"] ** 2)))
        bias = float(g["error"].mean() / g["real"].mean()) if g["real"].mean() != 0 else np.nan
        wape = float(g["error_abs"].sum() / g["real"].sum()) if g["real"].sum() != 0 else np.nan
        filas.append({
            "categoria": categoria,
            "metodo": metodo,
            "mape": round(mape, 4),
            "rmse_usd": round(rmse, 2),
            "sesgo_pct": round(bias, 4),
            "wape": round(wape, 4),
            "n_meses": int(len(g)),
        })
    metricas = pd.DataFrame(filas)

    # Métricas globales (ponderadas por monto real)
    globales: list[dict[str, Any]] = []
    for metodo, g in bt.groupby("metodo"):
        mape = float(g["error_pct"].mean())
        rmse = float(np.sqrt(np.mean(g["error"] ** 2)))
        wape = float(g["error_abs"].sum() / g["real"].sum())
        sesgo = float(g["error"].sum() / g["real"].sum())
        globales.append({
            "categoria": "TOTAL",
            "metodo": metodo,
            "mape": round(mape, 4),
            "rmse_usd": round(rmse, 2),
            "sesgo_pct": round(sesgo, 4),
            "wape": round(wape, 4),
            "n_meses": int(len(g)),
        })
    return pd.concat([metricas, pd.DataFrame(globales)], ignore_index=True)


def elegir_mejor_metodo(metricas: pd.DataFrame) -> dict[str, str]:
    """Selecciona el método con menor MAPE por categoría."""
    cat = metricas[metricas["categoria"] != "TOTAL"]
    mejores: dict[str, str] = {}
    for categoria, g in cat.groupby("categoria"):
        g = g.sort_values(["mape", "rmse_usd"])
        mejores[categoria] = str(g.iloc[0]["metodo"])
    return mejores


# ---------------------------------------------------------------------------
# Cierre proyectado y bandas
# ---------------------------------------------------------------------------
def proyectar_cierre(
    series: dict[str, pd.DataFrame],
    metricas: pd.DataFrame,
    mejores: dict[str, str],
    drivers: dict[str, pd.Series],
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """
    Proyecta el cierre 2026: real ene-oct + forecast nov-dic con el mejor método
    por categoría. Genera escenarios base/optimista/pesimista.
    """
    cutoff = pd.Timestamp(2026, 10, 1)
    meses_proy = [pd.Timestamp(2026, 11, 1), pd.Timestamp(2026, 12, 1)]
    categorias = series["costo"].columns
    filas_serie: list[dict[str, Any]] = []
    filas_metodos: list[dict[str, Any]] = []

    # Presupuesto y real 2025 para comparativos
    ppto_2026 = float(series["presupuesto"].loc["2026-01-01":"2026-12-01"].sum().sum())
    real_2025 = float(series["costo"].loc["2025-01-01":"2025-12-01"].sum().sum())
    cierre_total = 0.0
    real_ytd_total = 0.0
    bandas_total = 0.0

    for categoria in categorias:
        costo = series["costo"][categoria]
        ppto = series["presupuesto"][categoria]
        mejor = mejores.get(categoria, "run_rate_3m")

        # RMSE del mejor método para bandas
        m = metricas[(metricas["categoria"] == categoria) & (metricas["metodo"] == mejor)]
        rmse = float(m.iloc[0]["rmse_usd"]) if len(m) else float(np.nanstd(costo.dropna())) * 0.1
        if pd.isna(rmse) or rmse <= 0:
            rmse = float(np.nanmean(costo.dropna())) * 0.08

        real_ytd = float(costo.loc[(costo.index.year == 2026) & (costo.index <= cutoff)].sum())
        real_ytd_total += real_ytd
        proyecciones: dict[pd.Timestamp, float] = {}
        for target in meses_proy:
            proyecciones[target] = pronosticar(categoria, cutoff, target, mejor, series, drivers)

        # Serie mensual: real ene-oct + proyección nov-dic
        for fecha in pd.date_range("2026-01-01", "2026-12-01", freq="MS"):
            es_real = fecha <= cutoff
            valor_real = float(costo.get(fecha, np.nan)) if es_real else np.nan
            base = valor_real if es_real else proyecciones.get(fecha, np.nan)
            optimista = base
            pesimista = base
            if not es_real and pd.notna(base):
                optimista = max(0.0, base - 1.28 * rmse)
                pesimista = base + 1.28 * rmse
            filas_serie.append({
                "anio": 2026,
                "mes": fecha.month,
                "fecha": fecha,
                "categoria": categoria,
                "monto_real": valor_real if es_real else np.nan,
                "monto_presupuesto": float(ppto.get(fecha, np.nan)),
                "forecast_base": base,
                "forecast_optimista": optimista,
                "forecast_pesimista": pesimista,
                "es_real": bool(es_real),
                "metodo": mejor if not es_real else "Real",
            })
        cierre = real_ytd + sum(proyecciones.values())
        cierre_total += cierre
        bandas_total += 1.28 * rmse * np.sqrt(len(meses_proy))

        # Comparación de todos los métodos para nov-dic
        for target in meses_proy:
            for metodo in METODOS:
                val = pronosticar(categoria, cutoff, target, metodo, series, drivers)
                filas_metodos.append({
                    "anio": 2026,
                    "mes": target.month,
                    "fecha": target,
                    "categoria": categoria,
                    "metodo": metodo,
                    "monto_forecast": round(float(val), 2),
                })

    serie = pd.DataFrame(filas_serie)
    comparacion = pd.DataFrame(filas_metodos)
    resumen = {
        "anio": 2026,
        "mes_cierre": 10,
        "real_ytd": round(real_ytd_total, 2),
        "cierre_proyectado": round(cierre_total, 2),
        "banda_optimista": round(cierre_total - bandas_total, 2),
        "banda_pesimista": round(cierre_total + bandas_total, 2),
        "presupuesto_2026": round(float(ppto_2026), 2),
        "real_2025": round(real_2025, 2),
        "brecha_vs_presupuesto": round(cierre_total - float(ppto_2026), 2),
        "brecha_vs_presupuesto_pct": round((cierre_total - float(ppto_2026)) / float(ppto_2026), 4) if ppto_2026 else None,
        "variacion_vs_2025_pct": round((cierre_total - real_2025) / real_2025, 4) if real_2025 else None,
        "mejores_metodos": mejores,
    }
    return serie, comparacion, resumen


def ejecutar() -> dict[str, Any]:
    series, meses, drivers = preparar_series()
    LOG.info("Ejecutando backtesting (4 métodos × categorías × meses)...")
    bt = backtesting(series, meses, drivers)
    metricas = calcular_metricas(bt)
    mejores = elegir_mejor_metodo(metricas)
    LOG.info("Proyectando cierre 2026 y escenarios...")
    serie, comparacion, resumen = proyectar_cierre(series, metricas, mejores, drivers)

    guardar_parquet(bt, "forecast_backtesting", RUTA_PROCESSED)
    guardar_parquet(metricas, "forecast_metricas", RUTA_PROCESSED)
    guardar_parquet(serie, "forecast_serie_2026", RUTA_PROCESSED)
    guardar_parquet(comparacion, "forecast_comparacion_metodos_2026", RUTA_PROCESSED)
    with open(RUTA_PROCESSED / "forecast_cierre_2026.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)
    return resumen


def main() -> None:
    resumen = ejecutar()
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
