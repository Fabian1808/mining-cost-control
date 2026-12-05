# -*- coding: utf-8 -*-
"""Tests de la Fase 2: modelo dimensional, cubo y DuckDB."""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]


def test_llave_del_cubo_es_unica(cubo: pd.DataFrame) -> None:
    llave = ["anio", "mes", "id_cc", "id_elemento", "id_wbs"]
    assert not cubo.duplicated(subset=llave).any()


def test_columnas_calculadas_presentes(cubo: pd.DataFrame) -> None:
    requeridas = [
        "desviacion_abs", "desviacion_pct", "ejecucion_pct", "costo_unitario_usd_t",
        "acumulado_ytd", "acumulado_ltm", "forecast_cierre", "semaforo", "es_mes_cerrado",
    ]
    faltantes = [c for c in requeridas if c not in cubo.columns]
    assert not faltantes, f"Faltan columnas: {faltantes}"


def test_real_del_cubo_cuadra_con_el_hecho(cubo: pd.DataFrame, real: pd.DataFrame) -> None:
    total_cubo = cubo["monto_real"].sum()
    total_real = real["monto_usd"].sum()
    assert abs(total_cubo / total_real - 1) < 0.001


def test_cierre_2026_es_plausible(cubo: pd.DataFrame) -> None:
    cierre = cubo.loc[cubo["anio"] == 2026, "forecast_cierre"].sum()
    ppto = cubo.loc[cubo["anio"] == 2026, "monto_presupuesto_vigente"].sum()
    assert 100_000_000 < cierre < 125_000_000
    assert 0.95 < cierre / ppto < 1.10


def test_base_duckdb_consultable() -> None:
    ruta = RAIZ / "data" / "processed" / "um_andina.duckdb"
    if not ruta.exists():
        import pytest

        pytest.skip("Falta la base DuckDB.")
    con = duckdb.connect(str(ruta), read_only=True)
    try:
        filas = con.execute("select count(*) from cubo_costos").fetchone()[0]
        assert filas == 71_280
        tablas = {r[0] for r in con.execute("show tables").fetchall()}
        assert "cubo_costos" in tablas
    finally:
        con.close()


def test_resumenes_coherentes() -> None:
    ruta = RAIZ / "data" / "processed"
    mensual = pd.read_parquet(ruta / "cubo_resumen_mensual.parquet")
    area = pd.read_parquet(ruta / "cubo_resumen_area.parquet")
    categoria = pd.read_parquet(ruta / "cubo_resumen_categoria.parquet")
    assert len(mensual) == 60
    assert not area.empty and not categoria.empty
