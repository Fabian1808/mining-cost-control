# -*- coding: utf-8 -*-
"""Tests de la Fase 3: presupuesto, movimientos y semáforo."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.presupuesto import semaforo_desvio, validar_movimientos
from src.utils import leer_parquet

RAIZ = Path(__file__).resolve().parents[1]


def test_formulacion_2027() -> None:
    ruta = RAIZ / "data" / "processed" / "presupuesto_2027_formulado.parquet"
    if not ruta.exists():
        import pytest

        pytest.skip("Ejecuta `python -m src.presupuesto`.")
    ppto = pd.read_parquet(ruta)
    total = ppto["monto_presupuesto"].sum()
    assert 110_000_000 < total < 125_000_000
    assert (ppto["monto_presupuesto"] >= 0).all()
    assert set(ppto["naturaleza"].unique()) == {"OPEX", "CAPEX"}


def test_opex_mas_capex_iguala_total() -> None:
    ruta = RAIZ / "data" / "processed" / "presupuesto_2027_formulado.parquet"
    if not ruta.exists():
        import pytest

        pytest.skip("Ejecuta `python -m src.presupuesto`.")
    ppto = pd.read_parquet(ruta)
    total = ppto["monto_presupuesto"].sum()
    opex = ppto.loc[ppto["naturaleza"] == "OPEX", "monto_presupuesto"].sum()
    capex = ppto.loc[ppto["naturaleza"] == "CAPEX", "monto_presupuesto"].sum()
    assert abs((opex + capex) - total) < 0.01


def test_movimientos_validos(cfg: dict) -> None:
    mov = leer_parquet("fact_movimientos_presupuesto")
    validacion = validar_movimientos(mov)
    assert validacion["ok"] is True
    nombres = {c["check"] for c in validacion["checks"]}
    assert "Transferencias netas = 0" in nombres
    assert all(c["ok"] for c in validacion["checks"])
    assert validacion["total_suplementos"] >= 0
    assert validacion["total_reducciones"] >= 0


def test_semaforo_umbrales(cfg: dict) -> None:
    assert semaforo_desvio(0.02, cfg) == "Verde"
    assert semaforo_desvio(-0.05, cfg) == "Ámbar"
    assert semaforo_desvio(0.10, cfg) == "Rojo"
    assert semaforo_desvio(None, cfg) == "Sin datos"


def test_reporte_presupuesto_vs_real() -> None:
    ruta = RAIZ / "data" / "processed" / "reporte_ppto_vs_real_2026_10.parquet"
    if not ruta.exists():
        import pytest

        pytest.skip("Ejecuta `python -m src.presupuesto`.")
    rep = pd.read_parquet(ruta)
    assert not rep.empty
    assert {"area", "categoria", "monto_real", "monto_presupuesto", "desviacion_abs", "ejecucion_pct"}.issubset(rep.columns)
    assert rep["ejecucion_pct"].between(0, 3).all()


def test_presupuesto_vigente_2027() -> None:
    ruta = RAIZ / "data" / "processed" / "presupuesto_vigente_2027.parquet"
    if not ruta.exists():
        import pytest

        pytest.skip("Ejecuta `python -m src.presupuesto`.")
    vig = pd.read_parquet(ruta)
    assert not vig.empty
    assert vig["presupuesto_vigente"].sum() > 100_000_000
    assert vig["presupuesto_inicial"].sum() > 100_000_000
