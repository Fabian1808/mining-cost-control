# -*- coding: utf-8 -*-
"""Tests de utilidades compartidas y de sintaxis de la app Streamlit."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.utils import cargar_config, mesesEntre, semilla_rng

RAIZ = Path(__file__).resolve().parents[1]


def test_configuracion_base() -> None:
    cfg = cargar_config()
    assert cfg["semilla"] == 42
    assert cfg["unidad_minera"]["sigla"] == "UM-ANDINA"
    assert cfg["periodos"]["anio_en_curso"] == 2026
    assert cfg["evaluacion"]["iteraciones_montecarlo"] >= 5000


def test_meses_entre() -> None:
    assert mesesEntre("2026-10", "2027-02") == ["2026-10", "2026-11", "2026-12", "2027-01", "2027-02"]
    assert mesesEntre("2026-01", "2026-01") == ["2026-01"]


def test_semilla_reproducible() -> None:
    assert semilla_rng(7).integers(0, 1000, 5).tolist() == semilla_rng(7).integers(0, 1000, 5).tolist()


def test_roundtrip_parquet(tmp_path: Path) -> None:
    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    ruta = tmp_path / "prueba.parquet"
    df.to_parquet(ruta, index=False)
    leido = pd.read_parquet(ruta)
    pd.testing.assert_frame_equal(df, leido)


def test_app_compila_sin_errores() -> None:
    """Verifica sintaxis de todas las páginas sin levantar Streamlit."""
    archivos = [RAIZ / "app" / "Home.py", *sorted((RAIZ / "app" / "pages").glob("*.py"))]
    assert len(archivos) == 11
    for archivo in archivos:
        compile(archivo.read_text(encoding="utf-8"), str(archivo), "exec")
