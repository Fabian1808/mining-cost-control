# -*- coding: utf-8 -*-
"""Tests de la Fase 4: forecast, backtesting y cierre."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from tests.conftest import leer_json

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "data" / "processed"


def test_cuatro_metodos_comparados() -> None:
    metricas = pd.read_parquet(PROC / "forecast_metricas.parquet")
    assert set(metricas["metodo"].unique()) == {"run_rate_3m", "presupuesto_restante", "driver_based", "holt_winters"}
    assert metricas["mape"].between(0, 2).all()
    assert metricas["rmse_usd"].gt(0).all()


def test_mejor_metodo_es_driver_based() -> None:
    metricas = pd.read_parquet(PROC / "forecast_metricas.parquet")
    promedio = metricas.groupby("metodo")["mape"].mean()
    assert promedio.idxmin() == "driver_based"
    assert promedio.min() < 0.05


def test_cierre_2026_coherente() -> None:
    cierre = leer_json("forecast_cierre_2026.json")
    assert cierre["anio"] == 2026
    assert cierre["mes_cierre"] == 10
    assert 105_000_000 < cierre["cierre_proyectado"] < 120_000_000
    brecha = cierre["cierre_proyectado"] - cierre["presupuesto_2026"]
    assert abs(brecha - cierre["brecha_vs_presupuesto"]) < 1.0


def test_serie_forecast_completa() -> None:
    serie = pd.read_parquet(PROC / "forecast_serie_2026.parquet")
    assert serie["mes"].nunique() == 12
    cerrados = serie[serie["mes"] <= 10]
    futuros = serie[serie["mes"] >= 11]
    assert (cerrados["monto_real"] > 0).all()
    assert (cerrados["forecast_base"].fillna(0) > 0).all()
    assert futuros["monto_real"].fillna(0).sum() == 0
    assert (futuros["forecast_base"] > 0).all()


def test_bandas_de_incertidumbre() -> None:
    serie = pd.read_parquet(PROC / "forecast_serie_2026.parquet")
    futuros = serie[serie["mes"] >= 11]
    # En costos, el escenario optimista es el de menor costo.
    assert (futuros["forecast_optimista"] <= futuros["forecast_base"]).all()
    assert (futuros["forecast_base"] <= futuros["forecast_pesimista"]).all()
