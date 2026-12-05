# -*- coding: utf-8 -*-
"""3 · Real vs Presupuesto."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))
import comun  # noqa: E402

st.set_page_config(page_title="Real vs Presupuesto", page_icon="⚖️", layout="wide")
comun.aplicar_css()

cubo = comun.leer("cubo_costos")
if cubo.empty:
    comun.sin_datos()
    st.stop()
f = comun.filtros_globales(cubo)
sub = comun.aplicar_filtros(cubo, f, hasta_mes=True)
if sub.empty:
    st.warning("Sin datos para los filtros seleccionados.")
    st.stop()

st.title("⚖️ Real vs Presupuesto")
st.caption("Control mensual, acumulado YTD y drill-down Área → Centro de costo → Elemento")

real = sub["monto_real"].sum()
ppto = sub["monto_presupuesto_vigente"].sum()
desvio = real / ppto - 1 if ppto else None
c1, c2, c3, c4 = st.columns(4)
c1.metric("Real YTD", comun.usd(real))
c2.metric("Presupuesto YTD", comun.usd(ppto))
c3.metric("Desvío absoluto", comun.usd(real - ppto), comun.pct(desvio))
c4.metric("Ejecución", comun.pct(real / ppto) if ppto else "–")

mensual = sub.groupby(["mes", "periodo"], as_index=False).agg(real=("monto_real", "sum"), ppto=("monto_presupuesto_vigente", "sum"))
mensual["desvio_pct"] = mensual["real"] / mensual["ppto"].replace(0, pd.NA) - 1
fig = go.Figure()
fig.add_trace(go.Bar(x=mensual["periodo"], y=mensual["real"], name="Real", marker_color=comun.COLORES["real"]))
fig.add_trace(go.Bar(x=mensual["periodo"], y=mensual["ppto"], name="Presupuesto", marker_color=comun.COLORES["presupuesto"], opacity=0.75))
fig.add_trace(go.Scatter(x=mensual["periodo"], y=mensual["desvio_pct"] * mensual["ppto"], name="Desvío", mode="lines+markers", line=dict(color=comun.COLORES["desfavorable"], width=2), yaxis="y2"))
fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False, title="Desvío US$"))
comun.layout(fig, 420, "Real vs Presupuesto por mes")
st.plotly_chart(fig, width="stretch")

# Acumulado
acum = sub.groupby("periodo", as_index=False).agg(real=("monto_real", "sum"), ppto=("monto_presupuesto_vigente", "sum")).sort_values("periodo")
acum["real_acum"] = acum["real"].cumsum()
acum["ppto_acum"] = acum["ppto"].cumsum()
fig2 = go.Figure()
fig2.add_trace(go.Scatter(x=acum["periodo"], y=acum["real_acum"], name="Real acumulado", line=dict(color=comun.COLORES["real"], width=3)))
fig2.add_trace(go.Scatter(x=acum["periodo"], y=acum["ppto_acum"], name="Presupuesto acumulado", line=dict(color=comun.COLORES["presupuesto"], width=2, dash="dash")))
comun.layout(fig2, 320, "Acumulado YTD")
st.plotly_chart(fig2, width="stretch")

# Tabla con formato condicional
st.subheader("Tabla de control por área y categoría")
tabla = sub.groupby(["area", "categoria"], as_index=False).agg(real=("monto_real", "sum"), ppto=("monto_presupuesto_vigente", "sum"))
tabla["desvio"] = tabla["real"] - tabla["ppto"]
tabla["desvio_pct"] = tabla["desvio"] / tabla["ppto"].replace(0, pd.NA)
tabla["ejecucion_pct"] = tabla["real"] / tabla["ppto"].replace(0, pd.NA)
vista = tabla.copy()
vista["Real"] = vista["real"].map(comun.usd)
vista["Presupuesto"] = vista["ppto"].map(comun.usd)
vista["Desvío"] = vista["desvio"].map(comun.usd)
vista["Desvío %"] = vista["desvio_pct"].map(comun.pct)
vista["Ejecución"] = vista["ejecucion_pct"].map(comun.pct)
st.dataframe(vista[["area", "categoria", "Real", "Presupuesto", "Desvío", "Desvío %", "Ejecución"]], width="stretch", hide_index=True)
comun.descargar_excel(tabla, "real_vs_presupuesto")

# Drill-down
st.subheader("Drill-down Área → Centro de costo → Elemento")
areas = sorted(sub["area"].dropna().unique())
area_sel = st.selectbox("Área", areas, key="dd_area")
sub_area = sub[sub["area"] == area_sel]
ccs = sorted(sub_area["centro_costo"].dropna().unique())
cc_sel = st.selectbox("Centro de costo", ccs, key="dd_cc")
sub_cc = sub_area[sub_area["centro_costo"] == cc_sel]
detalle = sub_cc.groupby(["elemento", "categoria"], as_index=False).agg(real=("monto_real", "sum"), ppto=("monto_presupuesto_vigente", "sum"), forecast=("forecast_cierre", "sum"))
detalle["desvio"] = detalle["real"] - detalle["ppto"]
detalle["desvio_pct"] = detalle["desvio"] / detalle["ppto"].replace(0, pd.NA)
detalle = detalle.sort_values("desvio", ascending=False)
fig3 = px.bar(detalle.head(15), x="desvio", y="elemento", orientation="h", color="desvio", color_continuous_scale=["#1e8449", "#f7dc6f", "#c0392b"], labels={"desvio": "Desvío US$", "elemento": ""})
comun.layout(fig3, 420)
st.plotly_chart(fig3, width="stretch")
detalle_show = detalle.copy()
detalle_show["Real"] = detalle_show["real"].map(comun.usd)
detalle_show["Presupuesto"] = detalle_show["ppto"].map(comun.usd)
detalle_show["Desvío"] = detalle_show["desvio"].map(comun.usd)
detalle_show["Desvío %"] = detalle_show["desvio_pct"].map(comun.pct)
st.dataframe(detalle_show[["elemento", "categoria", "Real", "Presupuesto", "Desvío", "Desvío %"]], width="stretch", hide_index=True)

