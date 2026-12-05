# -*- coding: utf-8 -*-
"""9 · Evaluación de Proyectos."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))
import comun  # noqa: E402

st.set_page_config(page_title="Evaluación de Proyectos", page_icon="📈", layout="wide")
comun.aplicar_css()

proyectos = comun.leer("evaluacion_proyectos")
sens = comun.leer("evaluacion_sensibilidad")
mc = comun.leer("evaluacion_montecarlo")
flujos = comun.leer("evaluacion_flujos")
if proyectos.empty:
    comun.sin_datos("Ejecuta `python -m src.evaluacion_economica`.")
    st.stop()

st.title("📈 Evaluación Económica de Proyectos")
st.caption("VAN, TIR, payback, índice de rentabilidad, sensibilidad tornado, Monte Carlo y priorización bajo CAPEX")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Proyectos evaluados", len(proyectos))
c2.metric("Seleccionados", int(proyectos["seleccionado"].sum()))
c3.metric("CAPEX seleccionado", comun.usd(proyectos.loc[proyectos["seleccionado"], "capex_total_usd"].sum()))
c4.metric("VAN seleccionado", comun.usd(proyectos.loc[proyectos["seleccionado"], "van_usd"].sum()))

st.subheader("Tabla comparativa")
vista = proyectos.copy()
for c in ["capex_total_usd", "ahorro_anual_usd", "van_usd"]:
    vista[c] = vista[c].map(comun.usd)
vista["tir_pct"] = vista["tir_pct"].map(lambda x: f"{x:,.1f}%" if pd.notna(x) else "–")
vista["payback_anios"] = vista["payback_anios"].map(lambda x: f"{x:,.2f}" if pd.notna(x) else "–")
vista["indice_rentabilidad"] = vista["indice_rentabilidad"].map(lambda x: f"{x:,.2f}" if pd.notna(x) else "–")
vista["mc_prob_van_positivo"] = vista["mc_prob_van_positivo"].map(comun.pct)
vista["seleccionado"] = vista["seleccionado"].map({True: "Sí", False: "No"})
vista = vista[["prioridad", "proyecto", "capex_total_usd", "ahorro_anual_usd", "van_usd", "tir_pct", "payback_anios", "indice_rentabilidad", "mc_prob_van_positivo", "seleccionado"]]
vista.columns = ["#", "Proyecto", "CAPEX", "Ahorro anual", "VAN", "TIR", "Payback (años)", "Índice rent.", "Prob. VAN>0", "¿Aprobado?"]
st.dataframe(vista, width="stretch", hide_index=True)
comun.descargar_excel(proyectos, "evaluacion_proyectos")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Tornado de sensibilidad")
    if not sens.empty:
        proy = st.selectbox("Proyecto", sorted(sens["proyecto"].unique()))
        s = sens[sens["proyecto"] == proy].sort_values("impacto_usd")
        fig = go.Figure()
        fig.add_trace(go.Bar(y=s["variable"], x=s["van_bajo_usd"], orientation="h", name="Escenario bajo", marker_color=comun.COLORES["desfavorable"]))
        fig.add_trace(go.Bar(y=s["variable"], x=s["van_alto_usd"], orientation="h", name="Escenario alto", marker_color=comun.COLORES["favorable"]))
        base = s["van_base_usd"].iloc[0]
        fig.add_vline(x=base, line_dash="dash", line_color=comun.COLORES["azul"], annotation_text="VAN base")
        comun.layout(fig, 360)
        st.plotly_chart(fig, width="stretch")
with col2:
    st.subheader("Monte Carlo: distribución del VAN")
    if not mc.empty:
        proy_mc = st.selectbox("Proyecto MC", sorted(mc["proyecto"].unique()), key="mc_proy")
        d = mc[mc["proyecto"] == proy_mc]
        fig2 = px.histogram(d, x="van_usd", nbins=50, color_discrete_sequence=[comun.COLORES["azul"]])
        fig2.add_vline(x=0, line_dash="dash", line_color=comun.COLORES["desfavorable"])
        comun.layout(fig2, 360)
        st.plotly_chart(fig2, width="stretch")
        p = d["van_usd"].quantile([0.1, 0.5, 0.9])
        st.caption(f"P10: {comun.usd(p.loc[0.1])} · P50: {comun.usd(p.loc[0.5])} · P90: {comun.usd(p.loc[0.9])} · Prob(VAN>0): {comun.pct((d['van_usd']>0).mean())}")

st.subheader("Flujo de caja acumulado")
if not flujos.empty:
    proy_f = st.selectbox("Proyecto flujo", sorted(flujos["proyecto"].unique()), key="flujo_proy")
    ff = flujos[flujos["proyecto"] == proy_f].sort_values("periodo")
    fig3 = go.Figure()
    fig3.add_trace(go.Bar(x=ff["periodo"], y=ff["flujo_neto_usd"], name="Flujo neto", marker_color=comun.COLORES["azul"]))
    fig3.add_trace(go.Scatter(x=ff["periodo"], y=ff["flujo_acumulado_usd"], name="Acumulado", line=dict(color=comun.COLORES["forecast"], width=2.5), yaxis="y2"))
    fig3.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False))
    comun.layout(fig3, 360)
    st.plotly_chart(fig3, width="stretch")

st.subheader("Priorización bajo restricción de CAPEX")
prio = proyectos.sort_values("prioridad")[["prioridad", "proyecto", "capex_total_usd", "van_usd", "indice_rentabilidad", "seleccionado", "capex_acumulado"]].copy()
prio["capex_total_usd"] = prio["capex_total_usd"].map(comun.usd)
prio["van_usd"] = prio["van_usd"].map(comun.usd)
prio["capex_acumulado"] = prio["capex_acumulado"].map(comun.usd)
st.dataframe(prio, width="stretch", hide_index=True)

