# -*- coding: utf-8 -*-
"""8 · Contratistas."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))
import comun  # noqa: E402

st.set_page_config(page_title="Contratistas", page_icon="👷", layout="wide")
comun.aplicar_css()

cubo = comun.leer("cubo_costos")
val = comun.leer("contratistas_valorizacion")
ranking = comun.leer("contratistas_ranking")
kpis = comun.leer("contratistas_kpis")
if val.empty:
    comun.sin_datos("Ejecuta `python -m src.contratistas`.")
    st.stop()

f = comun.filtros_globales(cubo)
sub = val[(val["anio"] == f["anio"]) & (val["mes"] <= f["mes"])].copy()
if sub.empty:
    st.warning("Sin valorizaciones para el corte seleccionado.")
    st.stop()

st.title("👷 Valorización de Contratistas")
st.caption("Metrado × precio unitario, adicionales, reajustes, penalidades, retenciones y provisiones")

valor = sub["monto_valorizado"].sum()
neto = sub["monto_neto"].sum()
pen = sub["penalidades"].sum()
ret = sub["retencion"].sum()
prov = sub["provision_pendiente"].sum()
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Valorizado", comun.usd(valor))
c2.metric("Neto a pagar", comun.usd(neto))
c3.metric("Penalidades", comun.usd(pen))
c4.metric("Retenciones", comun.usd(ret))
c5.metric("Provisión pendiente", comun.usd(prov))

# Serie mensual valorizado vs presupuesto vs SAP
mensual = sub.groupby(["periodo", "mes"], as_index=False).agg(
    valorizado=("monto_valorizado", "sum"), presupuestado=("monto_presupuestado", "sum"), sap=("monto_ejecutado_sap", "sum")
).sort_values("mes")
fig = go.Figure()
fig.add_trace(go.Bar(x=mensual["periodo"], y=mensual["valorizado"], name="Valorizado", marker_color=comun.COLORES["azul"]))
fig.add_trace(go.Bar(x=mensual["periodo"], y=mensual["presupuestado"], name="Presupuestado", marker_color=comun.COLORES["gris"], opacity=0.75))
fig.add_trace(go.Scatter(x=mensual["periodo"], y=mensual["sap"], name="Ejecutado SAP", mode="lines+markers", line=dict(color=comun.COLORES["forecast"], width=2.5)))
comun.layout(fig, 380, "Valorizado vs Presupuestado vs SAP (US$)")
st.plotly_chart(fig, width="stretch")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Ranking por monto valorizado")
    top = sub.groupby(["contratista", "especialidad"], as_index=False).agg(valorizado=("monto_valorizado", "sum"), penalidades=("penalidades", "sum"), avance=("avance_pct", "mean")).sort_values("valorizado", ascending=False).head(12)
    fig2 = px.bar(top, x="valorizado", y="contratista", orientation="h", color="especialidad", color_discrete_sequence=comun.PALETA, labels={"valorizado": "Valorizado US$", "contratista": ""})
    comun.layout(fig2, 400)
    st.plotly_chart(fig2, width="stretch")
with col2:
    st.subheader("Penalidades por contratista")
    pen_df = sub.groupby("contratista", as_index=False).agg(penalidades=("penalidades", "sum"), retencion=("retencion", "sum")).sort_values("penalidades", ascending=False).head(12)
    fig3 = px.bar(pen_df, x="penalidades", y="contratista", orientation="h", color="penalidades", color_continuous_scale="Reds", labels={"penalidades": "Penalidades US$", "contratista": ""})
    comun.layout(fig3, 400)
    st.plotly_chart(fig3, width="stretch")

st.subheader("KPIs por especialidad")
if not kpis.empty:
    k = kpis[kpis["periodo"] == "ACUMULADO"].copy()
    k["Costo unitario"] = k.apply(lambda r: f"US$ {r['costo_unitario']:,.2f} / {r['unidad']}" if pd.notna(r["costo_unitario"]) else "–", axis=1)
    st.dataframe(k[["especialidad", "kpi", "Costo unitario", "metrado", "monto_valorizado", "penalidades"]], width="stretch", hide_index=True)

st.subheader("Ranking acumulado de contratistas")
if not ranking.empty:
    r = ranking.copy()
    for c in ["monto_valorizado", "monto_neto", "monto_presupuestado", "monto_ejecutado_sap", "penalidades", "retencion", "provision_pendiente"]:
        if c in r.columns:
            r[c] = r[c].map(comun.usd)
    r["desvio_vs_ppto_pct"] = r["desvio_vs_ppto_pct"].map(comun.pct)
    r["avance_promedio"] = r["avance_promedio"].map(comun.pct)
    st.dataframe(r[["contratista", "especialidad", "monto_valorizado", "monto_presupuestado", "desvio_vs_ppto_pct", "penalidades", "provision_pendiente", "avance_promedio"]], width="stretch", hide_index=True)
comun.descargar_excel(sub, "valorizacion_contratistas")

