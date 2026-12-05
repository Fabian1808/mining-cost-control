# -*- coding: utf-8 -*-
"""
control_costos.py – FASE 5
==========================
Control de costos mineros:

* Reporte mensual / YTD / LTM por área, proceso, categoría y elemento.
* Puente de desviaciones (waterfall): volumen, precio, eficiencia y otros.
* Top desviaciones favorables/desfavorables y detección de anomalías.
* Costos unitarios US$/t, US$/oz Au-eq, US$/m, US$/m³, US$/m perforado y cash cost.
* Drivers de costo, elasticidad, productividad y tendencias (MM3/6/12, YoY).

Ejecución:
    python -m src.control_costos --anio 2026 --mes 10
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import seasonal_decompose

try:
    from src.utils import RUTA_PROCESSED, cargar_config, configurar_logging, guardar_parquet, leer_parquet
except ImportError:  # pragma: no cover
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from src.utils import RUTA_PROCESSED, cargar_config, configurar_logging, guardar_parquet, leer_parquet  # type: ignore

LOG = configurar_logging()

# Reparto del efecto "tasa" entre precio y eficiencia (estimación documentada).
# En un caso real se reemplaza por índices de precios de facturas/contratos.
SHARE_PRECIO = {
    "Combustibles": 0.65,
    "Materiales": 0.40,
    "Repuestos": 0.35,
    "Energía": 0.50,
    "Contratistas": 0.25,
    "Mano de obra": 0.15,
    "Servicios": 0.20,
    "Depreciación": 0.00,
    "Seguros": 0.00,
    "Otros": 0.10,
}


def _cubo() -> pd.DataFrame:
    return leer_parquet("cubo_costos", RUTA_PROCESSED)


def _semaforo(x: float, cfg: dict[str, Any]) -> str:
    if pd.isna(x):
        return "Sin datos"
    u = cfg["presupuesto"]["umbral_semaforo"]
    if abs(x) <= u["verde_max"] / 100:
        return "Verde"
    if abs(x) <= u["ambar_max"] / 100:
        return "Ámbar"
    return "Rojo"


# ---------------------------------------------------------------------------
# 1. Reporte mensual / YTD / LTM
# ---------------------------------------------------------------------------
def _agregar_dim(df: pd.DataFrame, dim: str, nombre: str) -> pd.DataFrame:
    if dim not in df.columns:
        return pd.DataFrame()
    out = (
        df.groupby(dim, as_index=False)
        .agg(
            monto_real=("monto_real", "sum"),
            monto_presupuesto=("monto_presupuesto_vigente", "sum"),
            monto_forecast=("forecast_cierre", "sum"),
            t_tratadas=("t_tratadas", "max"),
        )
    )
    return out.rename(columns={dim: "nombre"}).assign(nivel=nombre)


def reporte_control_mensual(anio: int, mes: int, cfg: dict[str, Any] | None = None) -> pd.DataFrame:
    """Reporte del mes, YTD y LTM por área, proceso, CC, categoría y elemento."""
    if cfg is None:
        cfg = cargar_config()
    cubo = _cubo()
    corte = pd.Timestamp(anio, mes, 1)
    inicio_ltm = corte - pd.DateOffset(months=11)
    sub = cubo[(cubo["anio"] == anio) & (cubo["mes"] <= mes)].copy()
    mes_df = sub[sub["mes"] == mes].copy()
    ltm = cubo[(cubo["fecha_periodo"] >= inicio_ltm) & (cubo["fecha_periodo"] <= corte)].copy()

    dimensiones = [
        ("area", "Área"),
        ("proceso", "Proceso"),
        ("centro_costo", "Centro de costo"),
        ("categoria", "Categoría"),
        ("elemento", "Elemento"),
    ]
    partes: list[pd.DataFrame] = []
    for dim, nombre in dimensiones:
        m = _agregar_dim(mes_df, dim, nombre)
        y = _agregar_dim(sub, dim, nombre)
        ltm_df = _agregar_dim(ltm, dim, nombre)
        if m.empty:
            continue
        m = m.rename(columns={"monto_real": "real_mes", "monto_presupuesto": "ppto_mes", "monto_forecast": "forecast_mes", "t_tratadas": "t_mes"})
        y = y[["nombre", "nivel", "monto_real", "monto_presupuesto", "monto_forecast"]].rename(
            columns={"monto_real": "real_ytd", "monto_presupuesto": "ppto_ytd", "monto_forecast": "forecast_ytd"})
        ltm_df = ltm_df[["nombre", "nivel", "monto_real"]].rename(columns={"monto_real": "real_ltm"})
        out = m.merge(y, on=["nombre", "nivel"], how="left").merge(ltm_df, on=["nombre", "nivel"], how="left")
        out["desviacion_mes"] = out["real_mes"] - out["ppto_mes"]
        out["desviacion_pct"] = out["desviacion_mes"] / out["ppto_mes"].replace(0, np.nan)
        out["desviacion_ytd"] = out["real_ytd"] - out["ppto_ytd"]
        out["desviacion_ytd_pct"] = out["desviacion_ytd"] / out["ppto_ytd"].replace(0, np.nan)
        out["ejecucion_ytd_pct"] = out["real_ytd"] / out["ppto_ytd"].replace(0, np.nan)
        out["costo_unitario_usd_t"] = out["real_ytd"] / out["t_mes"].replace(0, np.nan)
        out["semaforo"] = out["desviacion_ytd_pct"].map(lambda x: _semaforo(x, cfg))
        out["anio"] = anio
        out["mes"] = mes
        partes.append(out)
    if not partes:
        return pd.DataFrame()
    return pd.concat(partes, ignore_index=True).sort_values(["nivel", "desviacion_ytd"], ascending=[True, False]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 2. Puente de desviaciones (waterfall)
# ---------------------------------------------------------------------------
def puente_desviaciones(anio: int, mes: int, cfg: dict[str, Any] | None = None) -> pd.DataFrame:
    """
    Descompone Presupuesto → Real YTD en:

        Efecto volumen    = (driver real − driver plan) × costo unitario presupuestado
        Efecto tasa       = (costo unitario real − costo unitario presupuestado) × driver real
        Efecto precio     = parte del efecto tasa atribuible a precios (share por categoría)
        Efecto eficiencia = resto del efecto tasa
        Otros             = residual
    """
    if cfg is None:
        cfg = cargar_config()
    cubo = _cubo()
    sub = cubo[(cubo["anio"] == anio) & (cubo["mes"] <= mes)]
    prod = sub.groupby("mes", as_index=False).agg(t_plan=("t_tratadas_plan", "max"), t_real=("t_tratadas", "max"))
    t_plan = float(prod["t_plan"].sum())
    t_real = float(prod["t_real"].sum())

    cat = (
        sub.groupby("categoria", as_index=False)
        .agg(monto_presupuesto=("monto_presupuesto_vigente", "sum"), monto_real=("monto_real", "sum"))
    )
    cat = cat[(cat["monto_presupuesto"] != 0) | (cat["monto_real"] != 0)].copy()
    filas: list[dict[str, Any]] = []
    total_ppto = float(cat["monto_presupuesto"].sum())
    total_real = float(cat["monto_real"].sum())
    filas.append({"orden": 0, "concepto": "Presupuesto YTD", "categoria": "TOTAL", "monto": total_ppto, "tipo": "base"})

    for i, (_, row) in enumerate(cat.iterrows(), start=1):
        ppto = float(row["monto_presupuesto"])
        real = float(row["monto_real"])
        if t_plan <= 0 or t_real <= 0:
            continue
        unit_ppto = ppto / t_plan
        unit_real = real / t_real
        volumen = (t_real - t_plan) * unit_ppto
        tasa = (unit_real - unit_ppto) * t_real
        share = SHARE_PRECIO.get(row["categoria"], 0.2)
        precio = tasa * share
        eficiencia = tasa - precio
        otros = real - ppto - volumen - precio - eficiencia
        for j, (concepto, monto, tipo) in enumerate([
            ("Volumen", volumen, "volumen"),
            ("Precio", precio, "precio"),
            ("Eficiencia", eficiencia, "eficiencia"),
            ("Otros", otros, "otros"),
        ]):
            filas.append({
                "orden": i * 10 + j,
                "concepto": concepto,
                "categoria": row["categoria"],
                "monto": round(float(monto), 2),
                "tipo": tipo,
            })
    filas.append({"orden": 9999, "concepto": "Real YTD", "categoria": "TOTAL", "monto": total_real, "tipo": "total"})
    out = pd.DataFrame(filas)
    # Verificación contable del puente
    efectos = out[~out["tipo"].isin(["base", "total"])]["monto"].sum()
    out.attrs["cierre_ok"] = bool(abs((total_ppto + efectos) - total_real) < 0.05)
    return out


def top_desviaciones(anio: int, mes: int, n: int = 10) -> pd.DataFrame:
    """Top N desviaciones favorables y desfavorables por CC-elemento."""
    cubo = _cubo()
    sub = cubo[(cubo["anio"] == anio) & (cubo["mes"] <= mes)]
    g = (
        sub.groupby(["area", "centro_costo", "elemento", "categoria"], as_index=False)
        .agg(monto_presupuesto=("monto_presupuesto_vigente", "sum"), monto_real=("monto_real", "sum"))
    )
    g["desviacion"] = g["monto_real"] - g["monto_presupuesto"]
    g["desviacion_pct"] = g["desviacion"] / g["monto_presupuesto"].replace(0, np.nan)
    g = g[g["monto_presupuesto"] > 0]
    desf = g.sort_values("desviacion", ascending=False).head(n).assign(tipo="Desfavorable")
    fav = g.sort_values("desviacion").head(n).assign(tipo="Favorable")
    return pd.concat([desf, fav], ignore_index=True)


def detectar_anomalias(anio: int, mes: int, umbral_z: float = 2.5) -> pd.DataFrame:
    """Detecta outliers con z-score y criterio IQR en costos diarios y mensuales."""
    real = leer_parquet("fact_real_diario")
    real = real[(real["anio"] == anio) & (real["mes"] <= mes)]
    diario = real.groupby("fecha", as_index=False)["monto_usd"].sum().rename(columns={"monto_usd": "valor"})
    diario["nivel"] = "Diario"
    cubo = _cubo()
    mensual = cubo[(cubo["anio"] == anio) & (cubo["mes"] <= mes)].groupby(["periodo", "categoria"], as_index=False)["monto_real"].sum()
    mensual = mensual.rename(columns={"periodo": "fecha", "monto_real": "valor"})
    mensual["fecha"] = pd.to_datetime(mensual["fecha"] + "-01")
    mensual["nivel"] = "Mensual-categoría"
    filas: list[pd.DataFrame] = []
    for nombre, df, grupo in [("Diario", diario, None), ("Mensual-categoría", mensual, "categoria")]:
        if df.empty:
            continue
        if grupo:
            def _z(s: pd.Series) -> pd.Series:
                med = s.median()
                mad = (s - med).abs().median()
                return (s - med) / (1.4826 * mad) if mad > 0 else pd.Series(0.0, index=s.index)
            df["zscore"] = df.groupby(grupo)["valor"].transform(_z)
            q1 = df.groupby(grupo)["valor"].transform(lambda s: s.quantile(0.25))
            q3 = df.groupby(grupo)["valor"].transform(lambda s: s.quantile(0.75))
        else:
            med = df["valor"].median()
            mad = (df["valor"] - med).abs().median()
            df["zscore"] = (df["valor"] - med) / (1.4826 * mad) if mad > 0 else 0.0
            q1 = df["valor"].quantile(0.25)
            q3 = df["valor"].quantile(0.75)
        iqr = q3 - q1
        df["iqr_outlier"] = (df["valor"] < q1 - 1.5 * iqr) | (df["valor"] > q3 + 1.5 * iqr)
        df["z_outlier"] = df["zscore"].abs() >= umbral_z
        df["alerta"] = df["iqr_outlier"] | df["z_outlier"]
        filas.append(df[df["alerta"]].copy())
    return pd.concat(filas, ignore_index=True) if filas else pd.DataFrame()


# ---------------------------------------------------------------------------
# 3. Costos unitarios
# ---------------------------------------------------------------------------
def costos_unitarios(anio: int, mes: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Resumen YTD y evolución mensual de costos unitarios por proceso."""
    cubo = _cubo()
    sub = cubo[(cubo["anio"] == anio) & (cubo["mes"] <= mes)].copy()
    prod = sub.groupby("mes", as_index=False).agg(
        t_tratadas=("t_tratadas", "max"), au_eq_oz=("au_eq_oz", "max"),
        metros=("metros_avance", "max"), m3=("m3_relleno", "max"), m_perf=("m_perforados", "max"))
    t = float(prod["t_tratadas"].sum())
    oz = float(prod["au_eq_oz"].sum())
    metros = float(prod["metros"].sum())
    m3 = float(prod["m3"].sum())
    m_perf = float(prod["m_perf"].sum())
    total_real = float(sub["monto_real"].sum())
    cash = float(sub[(sub["categoria"] != "Depreciación") & (sub["naturaleza"] != "CAPEX")]["monto_real"].sum())

    filas: list[dict[str, Any]] = []
    for proceso, g in sub.groupby("proceso"):
        filas.append({
            "nivel": "Proceso",
            "nombre": proceso,
            "monto_real": g["monto_real"].sum(),
            "monto_presupuesto": g["monto_presupuesto_vigente"].sum(),
            "costo_unitario_usd_t": g["monto_real"].sum() / t if t else np.nan,
        })
    for area, g in sub.groupby("area"):
        filas.append({
            "nivel": "Área",
            "nombre": area,
            "monto_real": g["monto_real"].sum(),
            "monto_presupuesto": g["monto_presupuesto_vigente"].sum(),
            "costo_unitario_usd_t": g["monto_real"].sum() / t if t else np.nan,
        })
    for tipo, g in sub.groupby("tipo_costo"):
        filas.append({
            "nivel": "Fijo/Variable",
            "nombre": tipo,
            "monto_real": g["monto_real"].sum(),
            "monto_presupuesto": g["monto_presupuesto_vigente"].sum(),
            "costo_unitario_usd_t": g["monto_real"].sum() / t if t else np.nan,
        })
    resumen = pd.DataFrame(filas)
    resumen["anio"] = anio
    resumen["mes"] = mes
    resumen["t_tratadas"] = t

    kpis = {
        "costo_unitario_total_usd_t": total_real / t if t else np.nan,
        "costo_unitario_oz_au_eq": total_real / oz if oz else np.nan,
        "cash_cost_usd_oz": cash / oz if oz else np.nan,
        "costo_unitario_m_avance": total_real / metros if metros else np.nan,
        "costo_unitario_m3_relleno": total_real / m3 if m3 else np.nan,
        "costo_unitario_m_perforado": total_real / m_perf if m_perf else np.nan,
    }
    resumen = pd.concat([resumen, pd.DataFrame([{"nivel": "KPI", "nombre": k, "monto_real": v, "monto_presupuesto": np.nan, "costo_unitario_usd_t": np.nan, "anio": anio, "mes": mes, "t_tratadas": t} for k, v in kpis.items()])], ignore_index=True)

    # Evolución mensual por proceso
    mensual = (
        sub.groupby(["anio", "mes", "periodo", "proceso"], as_index=False)
        .agg(monto_real=("monto_real", "sum"), monto_presupuesto=("monto_presupuesto_vigente", "sum"))
    )
    prod_m = sub.groupby(["anio", "mes"], as_index=False).agg(t_tratadas=("t_tratadas", "max"), au_eq_oz=("au_eq_oz", "max"))
    mensual = mensual.merge(prod_m, on=["anio", "mes"], how="left")
    mensual["costo_unitario_usd_t"] = mensual["monto_real"] / mensual["t_tratadas"]
    mensual["costo_unitario_oz"] = mensual["monto_real"] / mensual["au_eq_oz"]
    return resumen, mensual


# ---------------------------------------------------------------------------
# 4. Drivers y productividad
# ---------------------------------------------------------------------------
def _datos_fisicos() -> pd.DataFrame:
    """Construye una tabla mensual de drivers físicos y costos."""
    cubo = _cubo()
    costo = cubo.groupby(["anio", "mes", "periodo"], as_index=False)["monto_real"].sum()
    prod = leer_parquet("fact_produccion_mensual")[["anio", "mes", "t_tratadas", "metros_avance", "m3_relleno", "m_perforados", "factor_potencia_kg_t"]]
    rrhh = leer_parquet("fact_rrhh_hh").groupby(["anio", "mes"], as_index=False).agg(horas_hombre=("horas_hombre", "sum"))
    equipos = leer_parquet("fact_equipos").groupby(["anio", "mes"], as_index=False).agg(
        horas_equipo=("horas_operativas", "sum"), diesel_l=("consumo_diesel_l", "sum"),
        energia_kwh=("consumo_energia_kwh", "sum"), disponibilidad=("disponibilidad_mecanica", "mean"),
        utilizacion=("utilizacion", "mean"))
    real = leer_parquet("fact_real_diario")
    dim_el = leer_parquet("dim_elemento_costo")[["id_elemento", "subcategoria"]]
    real = real.merge(dim_el, on="id_elemento", how="left")
    fisicos = real.groupby(["anio", "mes", "subcategoria"], as_index=False)["cantidad"].sum()
    explosivos = fisicos[fisicos["subcategoria"] == "Explosivos"].groupby(["anio", "mes"], as_index=False)["cantidad"].sum().rename(columns={"cantidad": "explosivo_kg"})
    shotcrete = fisicos[fisicos["subcategoria"] == "Shotcrete"].groupby(["anio", "mes"], as_index=False)["cantidad"].sum().rename(columns={"cantidad": "shotcrete_kg"})

    out = costo.merge(prod, on=["anio", "mes"], how="left")
    out = out.merge(rrhh, on=["anio", "mes"], how="left").merge(equipos, on=["anio", "mes"], how="left")
    out = out.merge(explosivos, on=["anio", "mes"], how="left").merge(shotcrete, on=["anio", "mes"], how="left")
    return out.sort_values(["anio", "mes"]).reset_index(drop=True)


def drivers_costos(anio: int, mes: int) -> pd.DataFrame:
    """Correlación y elasticidad entre costo mensual y cada driver."""
    datos = _datos_fisicos()
    datos = datos[(datos["anio"] < anio) | ((datos["anio"] == anio) & (datos["mes"] <= mes))]
    candidatos = ["t_tratadas", "metros_avance", "m3_relleno", "m_perforados", "horas_hombre",
                  "horas_equipo", "diesel_l", "energia_kwh", "explosivo_kg", "shotcrete_kg"]
    filas = []
    for driver in candidatos:
        d = datos[["monto_real", driver]].dropna()
        if len(d) < 6 or d[driver].nunique() < 2:
            continue
        corr = float(d["monto_real"].corr(d[driver]))
        # elasticidad log-log
        x = np.log(d[driver].replace(0, np.nan)).dropna()
        y = np.log(d.loc[x.index, "monto_real"].replace(0, np.nan)).dropna()
        x = x.loc[y.index]
        if len(x) >= 6 and x.nunique() > 1:
            coef = np.polyfit(x, y, 1)
            elasticidad = float(coef[0])
            pred = np.polyval(coef, x)
            ss_res = float(((y - pred) ** 2).sum())
            ss_tot = float(((y - y.mean()) ** 2).sum())
            r2 = 1 - ss_res / ss_tot if ss_tot else np.nan
        else:
            elasticidad, r2 = np.nan, np.nan
        filas.append({"driver": driver, "correlacion": round(corr, 4), "elasticidad": round(elasticidad, 4), "r2": round(float(r2), 4), "n_meses": int(len(d))})
    return pd.DataFrame(filas).sort_values("correlacion", ascending=False).reset_index(drop=True)


def productividad(anio: int, mes: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """KPIs mensuales y resumen de productividad y consumos específicos."""
    datos = _datos_fisicos()
    sub = datos[(datos["anio"] < anio) | ((datos["anio"] == anio) & (datos["mes"] <= mes))].copy()
    sub["t_por_hh"] = sub["t_tratadas"] / sub["horas_hombre"].replace(0, np.nan)
    sub["m_por_hh"] = sub["metros_avance"] / sub["horas_hombre"].replace(0, np.nan)
    sub["t_por_hora_equipo"] = sub["t_tratadas"] / sub["horas_equipo"].replace(0, np.nan)
    sub["kg_explosivo_t"] = sub["explosivo_kg"] / sub["t_tratadas"].replace(0, np.nan)
    sub["kwh_t"] = sub["energia_kwh"] / sub["t_tratadas"].replace(0, np.nan)
    sub["l_diesel_t"] = sub["diesel_l"] / sub["t_tratadas"].replace(0, np.nan)
    sub["kg_shotcrete_m"] = sub["shotcrete_kg"] / sub["metros_avance"].replace(0, np.nan)
    sub["costo_por_t"] = sub["monto_real"] / sub["t_tratadas"].replace(0, np.nan)

    mensual = sub[["anio", "mes", "periodo", "t_tratadas", "metros_avance", "horas_hombre", "horas_equipo",
                   "t_por_hh", "m_por_hh", "t_por_hora_equipo", "kg_explosivo_t", "kwh_t", "l_diesel_t",
                   "kg_shotcrete_m", "disponibilidad", "utilizacion", "costo_por_t"]].copy()

    resumen = pd.DataFrame([{
        "anio": anio,
        "mes_corte": mes,
        "t_por_hh_prom": float(mensual["t_por_hh"].mean()),
        "m_por_hh_prom": float(mensual["m_por_hh"].mean()),
        "t_por_hora_equipo_prom": float(mensual["t_por_hora_equipo"].mean()),
        "kg_explosivo_t_prom": float(mensual["kg_explosivo_t"].mean()),
        "kwh_t_prom": float(mensual["kwh_t"].mean()),
        "l_diesel_t_prom": float(mensual["l_diesel_t"].mean()),
        "kg_shotcrete_m_prom": float(mensual["kg_shotcrete_m"].mean()),
        "disponibilidad_prom": float(mensual["disponibilidad"].mean()),
        "utilizacion_prom": float(mensual["utilizacion"].mean()),
        "costo_por_t_prom": float(mensual["costo_por_t"].mean()),
    }])
    return mensual, resumen


# ---------------------------------------------------------------------------
# 5. Tendencias
# ---------------------------------------------------------------------------
def analisis_tendencia() -> pd.DataFrame:
    """Serie mensual de costo total con MM3/6/12, YoY y descomposición estacional."""
    cubo = _cubo()
    serie = cubo.groupby("fecha_periodo", as_index=False)["monto_real"].sum().sort_values("fecha_periodo")
    serie = serie.rename(columns={"fecha_periodo": "fecha"})
    serie = serie.set_index("fecha")
    serie["mm3"] = serie["monto_real"].rolling(3, min_periods=1).mean()
    serie["mm6"] = serie["monto_real"].rolling(6, min_periods=1).mean()
    serie["mm12"] = serie["monto_real"].rolling(12, min_periods=1).mean()
    serie["yoy_pct"] = serie["monto_real"].pct_change(12)
    # Descomposición estacional (solo con datos cerrados y suficientes)
    serie_cerrada = serie[serie["monto_real"] > 0]["monto_real"]
    if len(serie_cerrada) >= 24:
        try:
            desc = seasonal_decompose(serie_cerrada, model="additive", period=12)
            serie["tendencia"] = desc.trend
            serie["estacional"] = desc.seasonal
            serie["residuo"] = desc.resid
        except Exception:
            pass
    return serie.reset_index()


def ejecutar(anio: int = 2026, mes: int = 10, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    if cfg is None:
        cfg = cargar_config()
    LOG.info("Reporte mensual de control...")
    reporte = reporte_control_mensual(anio, mes, cfg)
    LOG.info("Puente de desviaciones y top desviaciones...")
    puente = puente_desviaciones(anio, mes, cfg)
    top = top_desviaciones(anio, mes)
    anomalias = detectar_anomalias(anio, mes)
    LOG.info("Costos unitarios, drivers, productividad y tendencias...")
    unitarios_resumen, unitarios_mensual = costos_unitarios(anio, mes)
    drivers = drivers_costos(anio, mes)
    prod_mensual, prod_resumen = productividad(anio, mes)
    tendencia = analisis_tendencia()

    guardar_parquet(reporte, f"control_reporte_{anio}_{mes}", RUTA_PROCESSED)
    guardar_parquet(puente, f"control_waterfall_{anio}_{mes}", RUTA_PROCESSED)
    guardar_parquet(top, f"control_top_desviaciones_{anio}_{mes}", RUTA_PROCESSED)
    guardar_parquet(anomalias, "control_anomalias", RUTA_PROCESSED)
    guardar_parquet(unitarios_resumen, "control_costos_unitarios", RUTA_PROCESSED)
    guardar_parquet(unitarios_mensual, "control_costos_unitarios_mensual", RUTA_PROCESSED)
    guardar_parquet(drivers, "control_drivers", RUTA_PROCESSED)
    guardar_parquet(prod_mensual, "control_productividad_mensual", RUTA_PROCESSED)
    guardar_parquet(prod_resumen, "control_productividad_resumen", RUTA_PROCESSED)
    guardar_parquet(tendencia, "control_tendencia", RUTA_PROCESSED)

    kpis = unitarios_resumen[unitarios_resumen["nivel"] == "KPI"].set_index("nombre")["monto_real"].to_dict()
    resumen = {
        "anio": anio,
        "mes_corte": mes,
        "kpis": {k: round(float(v), 4) for k, v in kpis.items() if pd.notna(v)},
        "filas_reporte": int(len(reporte)),
        "puente_cierra": bool(puente.attrs.get("cierre_ok", False)),
        "total_anomalias": int(len(anomalias)),
        "top_desviaciones": top.head(3)[["centro_costo", "elemento", "desviacion"]].to_dict(orient="records"),
        "drivers_top": drivers.head(3)[["driver", "correlacion", "elasticidad"]].to_dict(orient="records"),
        "productividad": prod_resumen.iloc[0].round(4).to_dict(),
    }
    with open(RUTA_PROCESSED / f"control_resumen_{anio}_{mes}.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2, default=str)
    return resumen


def main() -> None:
    parser = argparse.ArgumentParser(description="Control de costos, desviaciones y productividad")
    parser.add_argument("--anio", type=int, default=2026)
    parser.add_argument("--mes", type=int, default=10)
    args = parser.parse_args()
    resumen = ejecutar(args.anio, args.mes)
    print(json.dumps(resumen, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
