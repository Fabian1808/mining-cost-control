# -*- coding: utf-8 -*-
"""7 · Productividad y Drivers."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))
import comun  # noqa: E402

st.set_page_config(page_title="Productividad y Drivers", page_icon="⚙️", layout="wide")
comun.aplicar_css()

cubo = comun.leer("cubo_costos")
drivers = comun.leer("control_drivers")
prod = comun.leer("control_productividad_mensual")
prod_res = comun.leer("control_productividad_resumen")
if cubo.empty or prod.empty:
    comun.sin_datos("Ejecuta `python -m src.control_costos`.")
    st.stop()

f = comun.filtros_globales(cubo)
sub = comun.aplicar_filtros(cubo, f, hasta_mes=True)
p = prod[(prod["anio"] == f["anio"]) & (prod["mes"] <= f["mes"])] if not prod.empty else prod

st.title("⚙️ Productividad y Drivers")
st.caption("Inductores de costo, elasticidad, t/HH, disponibilidad y consumos específicos")

if not prod_res.empty:
    r = prod_res.iloc[0]
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("t/HH", comun.num(r.get("t_por_hh_prom"), 2))
    c2.metric("m/HH", comun.num(r.get("m_por_hh_prom"), 4))
    c3.metric("t/hora-equipo", comun.num(r.get("t_por_hora_equipo_prom"), 2))
    c4.metric("Disponibilidad", comun.pct(r.get("disponibilidad_prom")))
    c5.metric("Utilización", comun.pct(r.get("utilizacion_prom")))

# Serie mensual de productividad
if not p.empty:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=p["periodo"], y=p["t_por_hh"], name="t/HH", mode="lines+markers", line=dict(color=comun.COLORES["azul"], width=2)))
    fig.add_trace(go.Scatter(x=p["periodo"], y=p["t_por_hora_equipo"], name="t/hora-equipo", mode="lines+markers", line=dict(color=comun.COLORES["forecast"], width=2), yaxis="y2"))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False))
    comun.layout(fig, 340, "Evolución de productividad")
    st.plotly_chart(fig, width="stretch")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Consumos específicos")
    if not p.empty:
        cons = p.melt(id_vars=["periodo"], value_vars=["kg_explosivo_t", "kwh_t", "l_diesel_t"], var_name="Indicador", value_name="Valor")
        fig2 = px.line(cons, x="periodo", y="Valor", color="Indicador", color_discrete_sequence=comun.PALETA, markers=True)
        comun.layout(fig2, 340)
        st.plotly_chart(fig2, width="stretch")
with col2:
    st.subheader("Correlación costo–driver")
    if not drivers.empty:
        d = drivers.sort_values("correlacion", ascending=False)
        fig3 = px.bar(d, x="correlacion", y="driver", orientation="h", color="correlacion", color_continuous_scale="Blues", labels={"correlacion": "Correlación", "driver": ""})
        comun.layout(fig3, 340)
        st.plotly_chart(fig3, width="stretch")
        st.dataframe(d[["driver", "correlacion", "elasticidad", "r2"]], width="stretch", hide_index=True)

# Scatter costo vs driver con tendencia
st.subheader("Costo mensual vs driver (con línea de tendencia)")
mensual = sub.groupby(["anio", "mes", "periodo"], as_index=False).agg(costo=("monto_real", "sum"))
produccion = comun.leer("fact_produccion_mensual", "raw")
rrhh = comun.leer("fact_rrhh_hh", "raw").groupby(["anio", "mes"], as_index=False).agg(horas_hombre=("horas_hombre", "sum"))
equipos = comun.leer("fact_equipos", "raw").groupby(["anio", "mes"], as_index=False).agg(horas_equipo=("horas_operativas", "sum"), diesel_l=("consumo_diesel_l", "sum"))
if not produccion.empty:
    produccion = produccion[["anio", "mes", "t_tratadas", "metros_avance", "m3_relleno", "m_perforados"]]
    scatter = mensual.merge(produccion, on=["anio", "mes"], how="left").merge(rrhh, on=["anio", "mes"], how="left").merge(equipos, on=["anio", "mes"], how="left")
else:
    scatter = pd.DataFrame()
opciones = {
    "Toneladas tratadas": "t_tratadas",
    "Metros avanzados": "metros_avance",
    "m³ de relleno": "m3_relleno",
    "Metros perforados": "m_perforados",
    "Horas hombre": "horas_hombre",
    "Horas equipo": "horas_equipo",
    "Diésel (L)": "diesel_l",
}
etiqueta = st.selectbox("Selecciona el driver", list(opciones.keys()))
col = opciones[etiqueta]
if col in scatter.columns:
    fig4 = px.scatter(scatter, x=col, y="costo", labels={col: etiqueta, "costo": "Costo mensual US$"}, hover_data=["periodo"])
    datos_ajuste = scatter[[col, "costo"]].dropna()
    if len(datos_ajuste) >= 2 and datos_ajuste[col].nunique() > 1:
        pendiente, intercepto = np.polyfit(datos_ajuste[col], datos_ajuste["costo"], 1)
        x_ordenado = np.sort(datos_ajuste[col].unique())
        fig4.add_trace(go.Scatter(x=x_ordenado, y=intercepto + pendiente * x_ordenado, mode="lines", name="Tendencia OLS", line={"color": comun.COLORES["desfavorable"]}))
    comun.layout(fig4, 420)
    st.plotly_chart(fig4, width="stretch")
comun.descargar_excel(drivers, "drivers_costos")

