# -*- coding: utf-8 -*-
"""
comun.py – Utilidades compartidas del dashboard Streamlit (Fase 8).
"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

RUTA_APP = Path(__file__).resolve().parent
RUTA_PROYECTO = RUTA_APP.parent
RUTA_PROCESSED = RUTA_PROYECTO / "data" / "processed"
RUTA_RAW = RUTA_PROYECTO / "data" / "raw"

COLORES = {
    "real": "#1f4e79",
    "presupuesto": "#7f8c8d",
    "forecast": "#e67e22",
    "favorable": "#1e8449",
    "desfavorable": "#c0392b",
    "ambar": "#d68910",
    "verde": "#1e8449",
    "rojo": "#c0392b",
    "azul": "#1f4e79",
    "gris": "#7f8c8d",
    "morado": "#6c3483",
}

PALETA = ["#1f4e79", "#2e86c1", "#48c9b0", "#f39c12", "#c0392b", "#6c3483", "#7f8c8d", "#1e8449", "#d68910", "#a04000"]


# ---------------------------------------------------------------------------
# Carga de datos
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def leer(nombre: str, subdir: str = "processed") -> pd.DataFrame:
    """Lee un parquet del proyecto; devuelve DataFrame vacío si no existe."""
    base = RUTA_PROCESSED if subdir == "processed" else RUTA_RAW
    ruta = base / f"{nombre}.parquet"
    if not ruta.exists():
        return pd.DataFrame()
    try:
        return pd.read_parquet(ruta)
    except Exception:
        return pd.DataFrame()


@st.cache_data(show_spinner=False)
def cargar_base() -> dict[str, pd.DataFrame]:
    """Carga las tablas principales usadas por todas las páginas."""
    nombres = [
        "cubo_costos", "cubo_resumen_mensual", "cubo_resumen_area", "cubo_resumen_categoria",
        "forecast_serie_2026", "forecast_metricas", "forecast_comparacion_metodos_2026",
        "forecast_backtesting", "control_costos_unitarios", "control_costos_unitarios_mensual",
        "control_drivers", "control_productividad_mensual", "control_productividad_resumen",
        "control_tendencia", "control_anomalias", "contratistas_valorizacion",
        "contratistas_ranking", "contratistas_kpis", "evaluacion_proyectos",
        "evaluacion_sensibilidad", "evaluacion_montecarlo", "evaluacion_flujos",
        "presupuesto_2027_formulado", "presupuesto_vigente_2027",
    ]
    return {n: leer(n) for n in nombres}


@st.cache_data(show_spinner=False)
def cargar_control(anio: int, mes: int) -> dict[str, pd.DataFrame]:
    return {
        "waterfall": leer(f"control_waterfall_{anio}_{mes}"),
        "top_desviaciones": leer(f"control_top_desviaciones_{anio}_{mes}"),
        "reporte": leer(f"control_reporte_{anio}_{mes}"),
    }


# ---------------------------------------------------------------------------
# Filtros globales
# ---------------------------------------------------------------------------
def aplicar_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
        div[data-testid="stMetric"] {
            background: #ffffff; border: 1px solid #e5e9f0; border-radius: 12px;
            padding: 12px 14px; box-shadow: 0 2px 6px rgba(31,78,121,0.06);
        }
        div[data-testid="stMetricLabel"] {font-size: 0.82rem; color: #5b6b7c;}
        div[data-testid="stMetricValue"] {font-size: 1.3rem; color: #1f4e79;}
        h1, h2, h3 {color: #1f4e79;}
        .stTabs [data-baseweb="tab-list"] {gap: 8px;}
        .stTabs [data-baseweb="tab"] {border-radius: 8px 8px 0 0; padding: 8px 14px;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def filtros_globales(cubo: pd.DataFrame, mostrar: bool = True) -> dict[str, Any]:
    """Barra lateral de filtros globales. Devuelve un diccionario de filtros."""
    if mostrar:
        st.sidebar.markdown("## Filtros globales")
    anios = sorted(cubo["anio"].dropna().astype(int).unique().tolist()) if not cubo.empty else [2026]
    anio_default = 2026 if 2026 in anios else anios[-1]
    anio = st.sidebar.selectbox("Año", anios, index=anios.index(anio_default), key="f_anio")
    sub = cubo[cubo["anio"] == anio] if not cubo.empty else cubo
    meses = sorted(sub["mes"].dropna().astype(int).unique().tolist()) if not sub.empty else list(range(1, 13))
    # Para 2026 el mes de corte por defecto es el último mes con real
    if not sub.empty and (sub["monto_real"] > 0).any():
        mes_default = int(sub.loc[sub["monto_real"] > 0, "mes"].max())
    else:
        mes_default = max(meses)
    mes = st.sidebar.selectbox("Mes de corte", meses, index=meses.index(mes_default) if mes_default in meses else len(meses) - 1, key="f_mes")

    areas = st.sidebar.multiselect("Área", sorted(cubo["area"].dropna().unique().tolist()) if not cubo.empty else [], key="f_area")
    categorias = st.sidebar.multiselect("Categoría de costo", sorted(cubo["categoria"].dropna().unique().tolist()) if not cubo.empty else [], key="f_cat")
    naturaleza = st.sidebar.multiselect("Naturaleza", ["OPEX", "CAPEX"], key="f_nat")
    ccs = st.sidebar.multiselect("Centro de costo", sorted(cubo["centro_costo"].dropna().unique().tolist()) if not cubo.empty else [], key="f_cc")
    st.sidebar.markdown("---")
    st.sidebar.caption("UM-ANDINA · Datos sintéticos reproducibles (seed=42)")
    return {"anio": anio, "mes": mes, "areas": areas, "categorias": categorias, "naturaleza": naturaleza, "centros_costo": ccs}


def aplicar_filtros(df: pd.DataFrame, f: dict[str, Any], hasta_mes: bool = True) -> pd.DataFrame:
    if df.empty:
        return df
    out = df[df["anio"] == f["anio"]].copy()
    if hasta_mes:
        out = out[out["mes"] <= f["mes"]]
    if f.get("areas"):
        out = out[out["area"].isin(f["areas"])]
    if f.get("categorias"):
        out = out[out["categoria"].isin(f["categorias"])]
    if f.get("naturaleza"):
        out = out[out["naturaleza"].isin(f["naturaleza"])]
    if f.get("centros_costo"):
        out = out[out["centro_costo"].isin(f["centros_costo"])]
    return out


# ---------------------------------------------------------------------------
# Formato
# ---------------------------------------------------------------------------
def usd(x: float, decimals: int = 0) -> str:
    if x is None or pd.isna(x):
        return "–"
    if abs(x) >= 1_000_000:
        return f"US$ {x/1_000_000:,.2f} M"
    if abs(x) >= 1_000:
        return f"US$ {x/1_000:,.1f} K"
    return f"US$ {x:,.{decimals}f}"


def pct(x: float, decimals: int = 1) -> str:
    if x is None or pd.isna(x):
        return "–"
    return f"{x*100:,.{decimals}f}%"


def num(x: float, decimals: int = 1) -> str:
    if x is None or pd.isna(x):
        return "–"
    return f"{x:,.{decimals}f}"


def layout(fig: go.Figure, altura: int = 400, titulo: str | None = None) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=altura,
        margin=dict(l=30, r=20, t=50 if titulo else 20, b=30),
        title=titulo,
        font=dict(family="Segoe UI, Arial", size=12, color="#1c2833"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hoverlabel=dict(bgcolor="white", font_size=12),
    )
    # Plotly interpreta automáticamente los strings "YYYY-MM" como fechas y
    # puede autozoomear el eje de forma extraña. Para las series mensuales se
    # fuerza un eje categórico, preservando el orden cronológico de los datos.
    try:
        xs = fig.data[0].x if fig.data else None
        if xs is not None and len(xs) > 0:
            muestra = list(xs[:5])
            if all(isinstance(v, str) and len(v) == 7 and v[4] == "-" for v in muestra):
                fig.update_xaxes(type="category")
    except Exception:
        pass
    return fig


def descargar_excel(df: pd.DataFrame, nombre: str, etiqueta: str = "Descargar Excel") -> None:
    if df.empty:
        return
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        df.to_excel(writer, index=False, sheet_name="Datos")
    st.download_button(etiqueta, data=buffer.getvalue(), file_name=f"{nombre}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def tabla_estilizada(df: pd.DataFrame, cols_usd: list[str] | None = None, cols_pct: list[str] | None = None, altura: int | None = None) -> None:
    cols_usd = cols_usd or []
    cols_pct = cols_pct or []
    formato = {}
    for c in cols_usd:
        if c in df.columns:
            formato[c] = lambda v: usd(v)
    for c in cols_pct:
        if c in df.columns:
            formato[c] = lambda v: pct(v)
    vista = df.style.format(formato) if formato else df.style
    st.dataframe(vista, width="stretch", height=altura)


def sin_datos(mensaje: str = "Ejecuta primero el pipeline: `python -m src.generar_datos`, `python -m src.modelo_datos`, etc.") -> None:
    st.warning(f"No hay datos disponibles. {mensaje}")

