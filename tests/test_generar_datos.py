# -*- coding: utf-8 -*-
"""Tests de la Fase 1: generación de datos sintéticos."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.utils import leer_parquet, semilla_rng


def test_volumen_minimo_total() -> None:
    """El dataset debe superar las 400,000 filas (criterio de aceptación)."""
    tablas = [
        "fact_real_diario", "fact_presupuesto_mensual", "fact_movimientos_presupuesto",
        "fact_forecast_mensual", "fact_produccion_mensual", "fact_produccion_diaria",
        "fact_rrhh_hh", "fact_equipos", "fact_valorizacion_contratista", "fact_proyectos_inversion",
    ]
    total = sum(len(leer_parquet(t)) for t in tablas)
    assert total >= 400_000


def test_dimensiones_esperadas() -> None:
    """Las dimensiones tienen el tamaño definido en la especificación."""
    esperado = {
        "dim_centro_costo": 90,
        "dim_elemento_costo": 150,
        "dim_wbs_proyecto": 45,
        "dim_contratista": 25,
        "dim_proveedor": 300,
        "dim_material": 400,
    }
    for tabla, filas in esperado.items():
        assert len(leer_parquet(tabla)) == filas, tabla


def test_sin_nulos_criticos(real: pd.DataFrame) -> None:
    """No debe haber nulos en las columnas que sostienen el modelo de costos."""
    criticas = ["fecha", "anio", "mes", "id_cc", "id_elemento", "monto_usd", "categoria", "naturaleza"]
    assert real[criticas].isna().sum().sum() == 0
    assert (real["monto_usd"] > 0).all()


def test_produccion_en_rangos_fisicos(produccion: pd.DataFrame) -> None:
    """Leyes, recuperaciones y toneladas deben ser físicamente plausibles."""
    assert (produccion["t_tratadas"] > 0).all()
    assert produccion["ley_au_g_pt"].between(1.0, 5.0).all()
    assert produccion["ley_ag_g_pt"].between(50, 250).all()
    assert produccion["rec_au"].between(0.7, 1.0).all()
    assert produccion["au_eq_oz"].gt(0).all()


def test_presupuesto_calibrado(presupuesto: pd.DataFrame) -> None:
    """El presupuesto 2024 debe rondar los US$ 100 M definidos en la calibración."""
    total_2024 = presupuesto.loc[presupuesto["anio"] == 2024, "monto_presupuesto_inicial"].sum()
    assert abs(total_2024 / 100_000_000 - 1) < 0.01
    opex = presupuesto.loc[(presupuesto["anio"] == 2024) & (presupuesto["naturaleza"] == "OPEX"), "monto_presupuesto_inicial"].sum()
    capex = presupuesto.loc[(presupuesto["anio"] == 2024) & (presupuesto["naturaleza"] == "CAPEX"), "monto_presupuesto_inicial"].sum()
    assert abs(opex / 78_000_000 - 1) < 0.03
    assert abs(capex / 22_000_000 - 1) < 0.03


def test_eventos_sembrados(real: pd.DataFrame) -> None:
    """Deben existir provisiones de cierre y estacionalidad en combustibles."""
    assert real["es_provision"].sum() > 0
    comb = real[real["categoria"] == "Combustibles"].groupby(["anio", "mes"])["monto_usd"].sum()
    # El evento de alza de diésel (2025-04 a 2025-06) debe superar el promedio del año.
    evento = comb.loc[(2025, 4):(2025, 6)].mean()
    promedio_2025 = comb.loc[2025].mean()
    assert evento > promedio_2025 * 1.05


def test_reproducibilidad_semilla() -> None:
    """Dos generadores con la misma semilla producen la misma secuencia."""
    a = semilla_rng(42).normal(size=50)
    b = semilla_rng(42).normal(size=50)
    assert np.allclose(a, b)
