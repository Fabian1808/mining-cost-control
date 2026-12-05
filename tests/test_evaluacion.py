# -*- coding: utf-8 -*-
"""Tests de la Fase 7: evaluación económica de proyectos."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from tests.conftest import leer_json

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "data" / "processed"


def test_cinco_proyectos_evaluados() -> None:
    proy = pd.read_parquet(PROC / "evaluacion_proyectos.parquet")
    assert len(proy) == 5
    assert proy["van_usd"].notna().all()
    assert proy["capex_total_usd"].gt(0).all()
    assert proy["indice_rentabilidad"].notna().all()


def test_montecarlo_cinco_mil_escenarios() -> None:
    mc = pd.read_parquet(PROC / "evaluacion_montecarlo.parquet")
    assert len(mc) == 5 * 5000
    assert mc.groupby("proyecto").size().eq(5000).all()
    assert np.isfinite(mc["van_usd"]).all()


def test_priorizacion_respeta_capex(cfg: dict) -> None:
    proy = pd.read_parquet(PROC / "evaluacion_proyectos.parquet")
    seleccionados = proy[proy["seleccionado"]]
    assert seleccionados["capex_total_usd"].sum() <= cfg["evaluacion"]["capex_disponible_usd"] + 1
    assert (seleccionados["indice_rentabilidad"] > 1).all()
    assert proy["prioridad"].is_unique


def test_tornado_y_resumen() -> None:
    sens = pd.read_parquet(PROC / "evaluacion_sensibilidad.parquet")
    assert len(sens) == 5 * 4
    assert set(sens["variable"].unique()) == {"Tasa de descuento", "Ahorro esperado", "CAPEX", "Precio del metal"}

    resumen = leer_json("evaluacion_resumen.json")
    assert resumen["proyectos_evaluados"] == 5
    assert 0 <= resumen["van_seleccionado"]
