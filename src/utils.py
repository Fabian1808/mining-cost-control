# -*- coding: utf-8 -*-
"""
utils.py – Funciones de utilidad compartidas por todo el proyecto.

Rutas, carga de configuración, lectura/escritura de parquet y logging.
Los módulos de las Fases 2-10 importan de aquí para no duplicar lógica.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

# ---------------------------------------------------------------------------
# Rutas del proyecto (la raíz es la carpeta que contiene src/, config/, data/)
# ---------------------------------------------------------------------------
RUTA_PROYECTO = Path(__file__).resolve().parents[1]
RUTA_CONFIG = RUTA_PROYECTO / "config" / "parametros.yaml"
RUTA_RAW = RUTA_PROYECTO / "data" / "raw"
RUTA_PROCESSED = RUTA_PROYECTO / "data" / "processed"
RUTA_EXPORTS = RUTA_PROYECTO / "data" / "exports"
RUTA_DOCS = RUTA_PROYECTO / "docs"


def ruta_proyecto() -> Path:
    """Devuelve la ruta raíz del proyecto."""
    return RUTA_PROYECTO


def asegurar_directorios() -> None:
    """Crea las carpetas de datos si no existen (idempotente)."""
    for ruta in (RUTA_RAW, RUTA_PROCESSED, RUTA_EXPORTS, RUTA_DOCS):
        ruta.mkdir(parents=True, exist_ok=True)


def cargar_config(ruta: Path | str | None = None) -> dict[str, Any]:
    """Carga el YAML de parámetros del proyecto."""
    ruta = Path(ruta) if ruta else RUTA_CONFIG
    with open(ruta, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def guardar_parquet(df: pd.DataFrame, nombre: str, subdir: Path = RUTA_RAW) -> Path:
    """Guarda un DataFrame como parquet (compresión snappy) y devuelve la ruta."""
    subdir.mkdir(parents=True, exist_ok=True)
    ruta = subdir / f"{nombre}.parquet"
    df.to_parquet(ruta, index=False, compression="snappy")
    return ruta


def leer_parquet(nombre: str, subdir: Path = RUTA_RAW) -> pd.DataFrame:
    """Lee una tabla parquet desde data/raw (o processed)."""
    return pd.read_parquet(subdir / f"{nombre}.parquet")


def guardar_muestra_csv(df: pd.DataFrame, nombre: str, n: int = 5000) -> Path:
    """Guarda una muestra CSV (para revisión rápida humana) junto al parquet."""
    RUTA_RAW.mkdir(parents=True, exist_ok=True)
    ruta = RUTA_RAW / f"{nombre}_muestra.csv"
    df.head(n).to_csv(ruta, index=False, encoding="utf-8-sig")
    return ruta


def configurar_logging(nivel: int = logging.INFO) -> logging.Logger:
    """Configura logging con formato simple para la consola."""
    logging.basicConfig(
        level=nivel,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%H:%M:%S",
    )
    return logging.getLogger("um_andina")


def semilla_rng(semilla: int) -> np.random.Generator:
    """Devuelve un generador numpy reproducible con la semilla del proyecto."""
    return np.random.default_rng(semilla)


def mesesEntre(a: str, b: str) -> list[str]:
    """Lista de periodos 'YYYY-MM' inclusivos entre dos fechas 'YYYY-MM'."""
    ya, ma = map(int, a.split("-"))
    yb, mb = map(int, b.split("-"))
    out: list[str] = []
    y, m = ya, ma
    while (y, m) <= (yb, mb):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return out
