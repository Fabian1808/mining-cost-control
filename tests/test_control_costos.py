# -*- coding: utf-8 -*-
"""Tests de la Fase 5: control de costos, waterfall, unitarios y productividad."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "data" / "processed"


def test_reporte_mensual_por_niveles() -> None:
    rep = pd.read_parquet(PROC / "control_reporte_2026_10.parquet")
    assert not rep.empty
    assert {"Área", "Proceso", "Centro de costo", "Categoría", "Elemento"}.issubset(set(rep["nivel"]))
    assert (rep["desviacion_ytd"].notna()).any()


def test_waterfall_cierra_contablemente() -> None:
    w = pd.read_parquet(PROC / "control_waterfall_2026_10.parquet")
    base = w.loc[w["tipo"] == "base", "monto"].sum()
    total = w.loc[w["tipo"] == "total", "monto"].sum()
    efectos = w.loc[~w["tipo"].isin(["base", "total"]), "monto"].sum()
    assert abs((base + efectos) - total) < 0.05
    assert base > 0 and total > 0


def test_costos_unitarios_plausibles() -> None:
    resumen = pd.read_parquet(PROC / "control_costos_unitarios.parquet")
    kpis = resumen[resumen["nivel"] == "KPI"].set_index("nombre")["monto_real"]
    assert 80 < kpis["costo_unitario_total_usd_t"] < 300
    assert 400 < kpis["cash_cost_usd_oz"] < 1500
    assert 500 < kpis["costo_unitario_oz_au_eq"] < 2000


def test_drivers_y_productividad() -> None:
    drivers = pd.read_parquet(PROC / "control_drivers.parquet")
    assert not drivers.empty
    assert drivers.iloc[0]["correlacion"] > 0.9
    assert {"driver", "correlacion", "elasticidad", "r2"}.issubset(drivers.columns)

    prod = pd.read_parquet(PROC / "control_productividad_resumen.parquet").iloc[0]
    assert 1.0 < prod["t_por_hh_prom"] < 3.0
    assert 0.5 < prod["disponibilidad_prom"] < 1.0
    assert 0.5 < prod["utilizacion_prom"] < 1.0


def test_anomalias_y_tendencia() -> None:
    anomalias = pd.read_parquet(PROC / "control_anomalias.parquet")
    assert not anomalias.empty
    assert anomalias["alerta"].all()

    tendencia = pd.read_parquet(PROC / "control_tendencia.parquet")
    assert {"mm3", "mm6", "mm12", "yoy_pct"}.issubset(tendencia.columns)
    assert tendencia["mm12"].notna().sum() >= 12
