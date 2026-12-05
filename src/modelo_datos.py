# -*- coding: utf-8 -*-
"""
modelo_datos.py – FASE 2
========================
Construye el modelo dimensional tipo estrella y el "cubo" mensual de costos de
UM-ANDINA. Une Real + Presupuesto + Forecast + Producción por:

    año, mes, centro de costo, elemento de costo, WBS/proyecto

También crea una base DuckDB con vistas a los parquet y tablas del cubo, lista
para consultas SQL y para el dashboard.

Ejecución:
    python -m src.modelo_datos
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd

try:
    from src.utils import (
        RUTA_PROCESSED,
        RUTA_RAW,
        asegurar_directorios,
        cargar_config,
        configurar_logging,
        guardar_parquet,
        leer_parquet,
    )
except ImportError:  # pragma: no cover
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from src.utils import (  # type: ignore
        RUTA_PROCESSED,
        RUTA_RAW,
        asegurar_directorios,
        cargar_config,
        configurar_logging,
        guardar_parquet,
        leer_parquet,
    )

LOG = configurar_logging()

CLAVE = ["anio", "mes", "id_cc", "id_elemento", "id_wbs"]


def _normalizar_wbs(df: pd.DataFrame) -> pd.DataFrame:
    """Convierte WBS nulo en una clave técnica para poder cruzar tablas."""
    df = df.copy()
    df["id_wbs"] = df["id_wbs"].fillna("__OPEX__").astype(str)
    return df


def _version_inicial(anio: int, versiones: list[str]) -> str:
    return versiones[0] if versiones else "Aprobado"


def construir_cubo(cfg: dict[str, Any] | None = None) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Genera el cubo mensual y las tablas resumen para el dashboard."""
    if cfg is None:
        cfg = cargar_config()
    asegurar_directorios()

    dim_cc = leer_parquet("dim_centro_costo")
    dim_el = leer_parquet("dim_elemento_costo")
    dim_wbs = leer_parquet("dim_wbs_proyecto")
    real = leer_parquet("fact_real_diario")
    ppto = leer_parquet("fact_presupuesto_mensual")
    forecast = leer_parquet("fact_forecast_mensual")
    produccion = leer_parquet("fact_produccion_mensual")

    # ------------------------------------------------------------------
    # 1) Real mensual
    # ------------------------------------------------------------------
    real = _normalizar_wbs(real)
    real_m = (
        real.groupby(CLAVE, dropna=False)
        .agg(
            monto_real=("monto_usd", "sum"),
            cantidad_real=("cantidad", "sum"),
            n_transacciones=("id_transaccion", "count"),
        )
        .reset_index()
    )

    # ------------------------------------------------------------------
    # 2) Presupuesto: versión inicial y versión vigente
    # ------------------------------------------------------------------
    ppto = _normalizar_wbs(ppto)
    versiones = cfg["presupuesto"]["versiones"]
    filas_iniciales: list[pd.DataFrame] = []
    filas_vigentes: list[pd.DataFrame] = []
    for anio, lista in versiones.items():
        anio = int(anio)
        sub = ppto[ppto["anio"] == anio]
        if sub.empty:
            continue
        v_ini = _version_inicial(anio, lista)
        filas_iniciales.append(sub[sub["version"] == v_ini])
        v_vig = "Revisado" if "Revisado" in lista else v_ini
        filas_vigentes.append(sub[sub["version"] == v_vig])
    ppto_ini = pd.concat(filas_iniciales, ignore_index=True) if filas_iniciales else ppto.iloc[0:0]
    ppto_vig = pd.concat(filas_vigentes, ignore_index=True) if filas_vigentes else ppto.iloc[0:0]

    def _agg_ppto(df: pd.DataFrame, nombre: str) -> pd.DataFrame:
        out = (
            df.groupby(CLAVE, dropna=False)
            .agg(**{nombre: ("monto_presupuesto_inicial", "sum")})
            .reset_index()
        )
        return out

    ppto_ini_m = _agg_ppto(ppto_ini, "monto_presupuesto_inicial")
    ppto_vig_m = _agg_ppto(ppto_vig, "monto_presupuesto_vigente")

    # ------------------------------------------------------------------
    # 3) Forecast: última versión de cierre por año
    # ------------------------------------------------------------------
    forecast = _normalizar_wbs(forecast)
    forecast_m = pd.DataFrame()
    if not forecast.empty:
        # Para el cubo se usa el método "presupuesto_restante" (baseline) y la
        # última versión de cierre disponible de cada año.
        ultimo_cierre = forecast.groupby("anio")["mes_cierre"].max().to_dict()
        partes = []
        for anio, cierre in ultimo_cierre.items():
            sub = forecast[(forecast["anio"] == anio) & (forecast["mes_cierre"] == cierre)]
            # si hay varios métodos, prioriza presupuesto_restante
            if "presupuesto_restante" in set(sub["metodo"]):
                sub = sub[sub["metodo"] == "presupuesto_restante"]
            sub = sub.rename(columns={"mes_proyectado": "mes"})
            sub = sub.groupby(["anio", "mes", "id_cc", "id_elemento", "id_wbs"], dropna=False)["monto_forecast"].sum().reset_index()
            partes.append(sub)
        forecast_m = pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()

    # ------------------------------------------------------------------
    # 4) Producción mensual
    # ------------------------------------------------------------------
    prod_cols = [
        "anio", "mes", "t_tratadas", "t_tratadas_plan", "au_eq_oz", "oz_au", "oz_ag",
        "metros_avance", "m3_relleno", "m_perforados", "ley_au_g_pt", "precio_au", "es_forecast",
    ]
    prod = produccion[prod_cols].copy()

    # ------------------------------------------------------------------
    # 5) Cruce del cubo
    # ------------------------------------------------------------------
    cubo = real_m.merge(ppto_ini_m, on=CLAVE, how="outer")
    cubo = cubo.merge(ppto_vig_m, on=CLAVE, how="outer")
    if not forecast_m.empty:
        cubo = cubo.merge(forecast_m, on=CLAVE, how="outer")

    for c in ["monto_real", "monto_presupuesto_inicial", "monto_presupuesto_vigente", "monto_forecast", "n_transacciones"]:
        if c not in cubo.columns:
            cubo[c] = np.nan
        cubo[c] = cubo[c].fillna(0.0)
    cubo["id_wbs"] = cubo["id_wbs"].fillna("__OPEX__")

    # Dimensiones descriptivas
    cubo = cubo.merge(dim_cc[["id_cc", "nombre", "area", "proceso", "tipo", "responsable"]].rename(
        columns={"nombre": "centro_costo", "tipo": "tipo_cc"}), on="id_cc", how="left")
    cubo = cubo.merge(dim_el[["id_elemento", "nombre", "categoria", "subcategoria", "tipo_costo", "naturaleza", "cuenta_contable"]].rename(
        columns={"nombre": "elemento"}), on="id_elemento", how="left")
    cubo = cubo.merge(dim_wbs[["id_wbs", "nombre_proyecto", "tipo"]].rename(
        columns={"tipo": "tipo_wbs"}), on="id_wbs", how="left")
    cubo["nombre_proyecto"] = cubo["nombre_proyecto"].fillna("Operación (sin WBS)")
    cubo["tipo_wbs"] = cubo["tipo_wbs"].fillna("OPEX")
    cubo["periodo"] = cubo["anio"].astype(int).astype(str) + "-" + cubo["mes"].astype(int).astype(str).str.zfill(2)
    cubo["fecha_periodo"] = pd.to_datetime(cubo["periodo"] + "-01")

    # Forecast de cierre:
    #   - meses ya cerrados (con ejecución real) -> real ejecutado
    #   - meses futuros del año en curso          -> presupuesto remanente × desempeño YTD
    #   - años sin ejecución (2027 en formulación) -> presupuesto vigente como plan
    # Se calcula a nivel de cubo para que todas las combinaciones tengan
    # proyección (el fact_forecast de Fase 1 es una muestra para backtesting).
    ultimo_mes_real = cubo[cubo["monto_real"] > 0].groupby("anio")["mes"].max().to_dict()
    desempeno_anio: dict[int, float] = {}
    for anio, mes_corte in ultimo_mes_real.items():
        corte = cubo[(cubo["anio"] == anio) & (cubo["mes"] <= mes_corte)]
        ppto_corte = float(corte["monto_presupuesto_vigente"].sum())
        real_corte = float(corte["monto_real"].sum())
        desempeno_anio[int(anio)] = real_corte / ppto_corte if ppto_corte > 0 else 1.0
    mes_cierre_fila = cubo["anio"].map(ultimo_mes_real).fillna(0).astype(int)
    desempeno_fila = cubo["anio"].map(desempeno_anio).fillna(1.0)
    cubo["forecast_cierre"] = np.where(
        cubo["mes"] <= mes_cierre_fila,
        cubo["monto_real"],
        cubo["monto_presupuesto_vigente"] * desempeno_fila,
    )
    cubo["monto_forecast"] = np.where(
        cubo["mes"] <= mes_cierre_fila, 0.0, cubo["monto_presupuesto_vigente"] * desempeno_fila
    )

    # Producción del mes
    cubo = cubo.merge(prod, on=["anio", "mes"], how="left")

    # ------------------------------------------------------------------
    # 6) Columnas calculadas
    # ------------------------------------------------------------------
    cubo["desviacion_abs"] = cubo["monto_real"] - cubo["monto_presupuesto_vigente"]
    cubo["desviacion_pct"] = np.where(
        cubo["monto_presupuesto_vigente"] != 0,
        cubo["desviacion_abs"] / cubo["monto_presupuesto_vigente"],
        np.nan,
    )
    cubo["ejecucion_pct"] = np.where(
        cubo["monto_presupuesto_vigente"] != 0,
        cubo["monto_real"] / cubo["monto_presupuesto_vigente"],
        np.nan,
    )
    cubo["costo_unitario_usd_t"] = np.where(cubo["t_tratadas"] > 0, cubo["monto_real"] / cubo["t_tratadas"], np.nan)
    cubo["costo_unitario_forecast_usd_t"] = np.where(cubo["t_tratadas"] > 0, cubo["forecast_cierre"] / cubo["t_tratadas"], np.nan)

    cubo = cubo.sort_values(["anio", "mes", "id_cc", "id_elemento", "id_wbs"]).reset_index(drop=True)
    grupo = ["anio", "id_cc", "id_elemento", "id_wbs"]
    cubo["acumulado_ytd"] = cubo.groupby(grupo)["monto_real"].cumsum()
    cubo["acumulado_ppto_ytd"] = cubo.groupby(grupo)["monto_presupuesto_vigente"].cumsum()
    cubo["acumulado_forecast_ytd"] = cubo.groupby(grupo)["forecast_cierre"].cumsum()
    cubo["acumulado_ltm"] = cubo.groupby(["id_cc", "id_elemento", "id_wbs"])["monto_real"].transform(
        lambda s: s.rolling(12, min_periods=1).sum()
    )
    cubo["es_mes_cerrado"] = cubo["monto_real"] > 0

    semaforo = cfg["presupuesto"]["umbral_semaforo"]
    def _color(x: float) -> str:
        if pd.isna(x):
            return "Sin datos"
        if abs(x) <= semaforo["verde_max"] / 100:
            return "Verde"
        if abs(x) <= semaforo["ambar_max"] / 100:
            return "Ámbar"
        return "Rojo"
    cubo["semaforo"] = cubo["desviacion_pct"].map(_color)

    # Resúmenes agregados para consultas rápidas
    resumen_mensual = (
        cubo.groupby(["anio", "mes", "periodo"], as_index=False)
        .agg(
            monto_real=("monto_real", "sum"),
            monto_presupuesto=("monto_presupuesto_vigente", "sum"),
            monto_forecast=("forecast_cierre", "sum"),
            t_tratadas=("t_tratadas", "max"),
            au_eq_oz=("au_eq_oz", "max"),
            metros_avance=("metros_avance", "max"),
        )
    )
    resumen_mensual["costo_unitario_usd_t"] = resumen_mensual["monto_real"] / resumen_mensual["t_tratadas"]
    resumen_mensual["costo_unitario_oz"] = resumen_mensual["monto_real"] / resumen_mensual["au_eq_oz"]
    resumen_mensual["desviacion_pct"] = resumen_mensual["monto_real"] / resumen_mensual["monto_presupuesto"] - 1

    resumen_area = (
        cubo.groupby(["anio", "mes", "area"], as_index=False)
        .agg(monto_real=("monto_real", "sum"), monto_presupuesto=("monto_presupuesto_vigente", "sum"), monto_forecast=("forecast_cierre", "sum"))
    )
    resumen_area["desviacion_pct"] = resumen_area["monto_real"] / resumen_area["monto_presupuesto"].replace(0, np.nan) - 1

    resumen_categoria = (
        cubo.groupby(["anio", "mes", "categoria"], as_index=False)
        .agg(monto_real=("monto_real", "sum"), monto_presupuesto=("monto_presupuesto_vigente", "sum"), monto_forecast=("forecast_cierre", "sum"))
    )
    resumen_categoria["desviacion_pct"] = resumen_categoria["monto_real"] / resumen_categoria["monto_presupuesto"].replace(0, np.nan) - 1

    resumenes = {
        "cubo_resumen_mensual": resumen_mensual,
        "cubo_resumen_area": resumen_area,
        "cubo_resumen_categoria": resumen_categoria,
    }
    return cubo, resumenes


def guardar_modelo(cubo: pd.DataFrame, resumenes: dict[str, pd.DataFrame]) -> dict[str, Any]:
    """Guarda parquet, crea la base DuckDB y devuelve un resumen."""
    guardar_parquet(cubo, "cubo_costos", RUTA_PROCESSED)
    for nombre, df in resumenes.items():
        guardar_parquet(df, nombre, RUTA_PROCESSED)

    # Base DuckDB con vistas a los parquet (esquema estrella consultable con SQL)
    ruta_db = RUTA_PROCESSED / "um_andina.duckdb"
    if ruta_db.exists():
        ruta_db.unlink()
    con = duckdb.connect(str(ruta_db))
    tablas_raw = [
        "dim_fecha", "dim_centro_costo", "dim_elemento_costo", "dim_wbs_proyecto",
        "dim_contratista", "dim_proveedor", "dim_material", "fact_real_diario",
        "fact_presupuesto_mensual", "fact_movimientos_presupuesto", "fact_forecast_mensual",
        "fact_produccion_mensual", "fact_produccion_diaria", "fact_rrhh_hh",
        "fact_equipos", "fact_valorizacion_contratista", "fact_proyectos_inversion",
    ]
    for tabla in tablas_raw:
        ruta = (RUTA_RAW / f"{tabla}.parquet").as_posix().replace("'", "''")
        con.execute(f"CREATE OR REPLACE VIEW {tabla} AS SELECT * FROM read_parquet('{ruta}')")
    ruta_cubo = (RUTA_PROCESSED / "cubo_costos.parquet").as_posix().replace("'", "''")
    con.execute(f"CREATE OR REPLACE TABLE cubo_costos AS SELECT * FROM read_parquet('{ruta_cubo}')")
    for nombre in resumenes:
        ruta = (RUTA_PROCESSED / f"{nombre}.parquet").as_posix().replace("'", "''")
        con.execute(f"CREATE OR REPLACE TABLE {nombre} AS SELECT * FROM read_parquet('{ruta}')")
    con.close()

    resumen = {
        "filas_cubo": int(len(cubo)),
        "columnas_cubo": int(cubo.shape[1]),
        "periodo_min": str(cubo["periodo"].min()),
        "periodo_max": str(cubo["periodo"].max()),
        "monto_real_total": round(float(cubo["monto_real"].sum()), 2),
        "monto_presupuesto_total": round(float(cubo["monto_presupuesto_vigente"].sum()), 2),
        "ruta_duckdb": str(ruta_db),
        "tablas_resumen": {k: int(len(v)) for k, v in resumenes.items()},
    }
    with open(RUTA_PROCESSED / "resumen_modelo.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)
    return resumen


def main() -> None:
    cfg = cargar_config()
    cubo, resumenes = construir_cubo(cfg)
    resumen = guardar_modelo(cubo, resumenes)
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
