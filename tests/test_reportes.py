# -*- coding: utf-8 -*-
"""Tests de la Fase 9: reportes Excel y PowerPoint."""
from __future__ import annotations

from pathlib import Path

import openpyxl
import pytest
from pptx import Presentation

RAIZ = Path(__file__).resolve().parents[1]
EXPORTS = RAIZ / "data" / "exports"


def test_excel_mensual() -> None:
    ruta = EXPORTS / "reporte_costos_2026_10.xlsx"
    if not ruta.exists():
        pytest.skip("Ejecuta `python -m src.reportes --mes 2026-10`.")
    wb = openpyxl.load_workbook(ruta)
    esperadas = {"Resumen", "Real vs Ppto", "Forecast", "Costo Unitario", "Desviaciones", "Contratistas", "Notas"}
    assert esperadas.issubset(set(wb.sheetnames))
    for hoja in esperadas:
        assert wb[hoja].max_row > 1


def test_powerpoint_comite() -> None:
    ruta = EXPORTS / "comite_costos_2026_10.pptx"
    if not ruta.exists():
        pytest.skip("Ejecuta `python -m src.reportes --mes 2026-10`.")
    pres = Presentation(ruta)
    assert 8 <= len(pres.slides) <= 10
    # Debe existir texto de portada y de comité
    textos = " ".join(
        shape.text for slide in pres.slides for shape in slide.shapes if hasattr(shape, "text")
    )
    assert "Comité de Costos" in textos
    assert "UM-ANDINA" in textos
