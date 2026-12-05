# -*- coding: utf-8 -*-
"""Tests de la Fase 6: valorización de contratistas."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "data" / "processed"


def test_valorizacion_coherente() -> None:
    val = pd.read_parquet(PROC / "contratistas_valorizacion.parquet")
    assert not val.empty
    assert val["id_contratista"].nunique() == 25
    # Neto = valorizado − penalidades − retenciones
    calculado = val["monto_valorizado"] - val["penalidades"] - val["retencion"]
    assert np.allclose(val["monto_neto"], calculado, atol=0.02)
    assert (val["penalidades"] >= 0).all()
    assert (val["retencion"] >= 0).all()


def test_valorizado_alineado_al_presupuesto(presupuesto: pd.DataFrame) -> None:
    """El valorizado 2024-2026 debe estar en el orden del presupuesto de contratistas."""
    val = pd.read_parquet(PROC / "contratistas_valorizacion.parquet")
    val_hist = val[val["anio"].between(2024, 2026)]["monto_valorizado"].sum()
    ppto = presupuesto[
        (presupuesto["anio"].between(2024, 2026))
        & (presupuesto["categoria"] == "Contratistas")
        & (presupuesto["version_vigente"])
    ]["monto_presupuesto"].sum()
    assert 0.80 < val_hist / ppto < 1.10


def test_ranking_y_kpis() -> None:
    ranking = pd.read_parquet(PROC / "contratistas_ranking.parquet")
    assert len(ranking) == 25
    assert ranking["ranking_costo"].is_unique

    kpis = pd.read_parquet(PROC / "contratistas_kpis.parquet")
    assert "ACUMULADO" in set(kpis["periodo"])
    acum = kpis[kpis["periodo"] == "ACUMULADO"]
    assert (acum["costo_unitario"] > 0).all()
