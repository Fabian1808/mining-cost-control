# -*- coding: utf-8 -*-
"""Fixtures compartidos por la suite de tests de UM-ANDINA."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
PROC = RAIZ / "data" / "processed"
EXPORTS = RAIZ / "data" / "exports"


@pytest.fixture(scope="session")
def cfg() -> dict:
    from src.utils import cargar_config

    return cargar_config()


@pytest.fixture(scope="session")
def cubo() -> pd.DataFrame:
    ruta = PROC / "cubo_costos.parquet"
    if not ruta.exists():
        pytest.skip("Falta el cubo. Ejecuta `python -m src.modelo_datos`.")
    return pd.read_parquet(ruta)


@pytest.fixture(scope="session")
def real() -> pd.DataFrame:
    return pd.read_parquet(RAW / "fact_real_diario.parquet")


@pytest.fixture(scope="session")
def presupuesto() -> pd.DataFrame:
    return pd.read_parquet(RAW / "fact_presupuesto_mensual.parquet")


@pytest.fixture(scope="session")
def produccion() -> pd.DataFrame:
    return pd.read_parquet(RAW / "fact_produccion_mensual.parquet")


def leer_json(nombre: str, carpeta: Path = PROC) -> dict:
    ruta = carpeta / nombre
    if not ruta.exists():
        pytest.skip(f"Falta {ruta.name}. Ejecuta el pipeline.")
    return json.loads(ruta.read_text(encoding="utf-8"))
