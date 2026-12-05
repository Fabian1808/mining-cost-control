# -*- coding: utf-8 -*-
"""6 · Desviaciones y Tendencias."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))
import comun  # noqa: E402

st.set_page_config(page_title="Desviaciones y Tendencias", page_icon="🌊", layout="wide")
comun.aplicar_css()

cubo = comun.leer("cubo_costos")
if cubo.empty:
    comun.sin_datos()
    st.stop()
f = comun.filtros_globales(cubo)
control = comun.cargar_control(f["anio"], f["mes"])
waterfall = control["waterfall"]
top = control["top_desviaciones"]
anomalias = comun.leer("control_anomalias")
tendencia = comun.leer("control_tendencia")
sub = comun.aplicar_filtros(cubo, f, hasta_mes=True)

st.title("🌊 Desviaciones y Tendencias")
st.caption("Puente Presupuesto → Real, heatmap, top desviaciones, anomalías y estacionalidad")

# Waterfall
st.subheader("Puente de desviaciones (waterfall)")
if not waterfall.empty:
    efectos = waterfall[~waterfall["tipo"].isin(["base", "total"])].groupby("tipo", as_index=False)["monto"].sum()
    base = float(waterfall.loc[waterfall["tipo"] == "base", "monto"].sum())
    real = float(waterfall.loc[waterfall["tipo"] == "total", "monto"].sum())
    orden = ["volumen", "precio", "eficiencia", "otros"]
    etiquetas = {"volumen": "Volumen", "precio": "Precio", "eficiencia": "Eficiencia", "otros": "Otros"}
    valores = [base] + [float(efectos.loc[efectos["tipo"] == t, "monto"].sum()) for t in orden] + [real]
    medidas = ["absolute"] + ["relative"] * 4 + ["total"]
    fig = go.Figure(go.Waterfall(
        x=["Presupuesto"] + [etiquetas[t] for t in orden] + ["Real"],
        y=valores,
        measure=medidas,
        connector={"line": {"color": "#7f8c8d"}},
        increasing={"marker": {"color": comun.COLORES["desfavorable"]}},
        decreasing={"marker": {"color": comun.COLORES["favorable"]}},
        totals={"marker": {"color": comun.COLORES["azul"]}},
        text=[f"{v/1e6:,.2f} M" for v in valores],
        textposition="outside",
    ))
    comun.layout(fig, 420, "Presupuesto → Real YTD (US$)")
    st.plotly_chart(fig, width="stretch")
    st.caption("Metodología: efecto volumen = (driver real − driver plan) × costo unitario presupuestado; efecto tasa se reparte entre precio y eficiencia según la categoría. El puente cierra contablemente.")
else:
    st.caption("Sin puente para el corte seleccionado.")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Heatmap mes × categoría")
    if not sub.empty:
        heat = sub.groupby(["mes", "categoria"], as_index=False).agg(real=("monto_real", "sum"), ppto=("monto_presupuesto_vigente", "sum"))
        heat["desvio_pct"] = heat["real"] / heat["ppto"].replace(0, pd.NA) - 1
        pivot = heat.pivot(index="categoria", columns="mes", values="desvio_pct")
        fig2 = px.imshow(pivot, aspect="auto", color_continuous_scale=["#1e8449", "#f7dc6f", "#c0392b"], labels=dict(x="Mes", y="Categoría", color="Desvío %"))
        comun.layout(fig2, 380)
        st.plotly_chart(fig2, width="stretch")
with col2:
    st.subheader("Top desviaciones YTD")
    if not top.empty:
        t = top.copy()
        t["abs"] = t["desviacion"].abs()
        t = t.sort_values("abs", ascending=False).head(12)
        fig3 = px.bar(t, x="desviacion", y="elemento", orientation="h", color="tipo", color_discrete_map={"Desfavorable": comun.COLORES["desfavorable"], "Favorable": comun.COLORES["favorable"]}, labels={"desviacion": "Desvío US$", "elemento": ""})
        comun.layout(fig3, 380)
        st.plotly_chart(fig3, width="stretch")

# Anomalías
st.subheader("Detección de anomalías")
if not anomalias.empty:
    anom = anomalias[anomalias["fecha"].dt.year == f["anio"]] if "fecha" in anomalias.columns else anomalias
    st.caption(f"{len(anom)} alertas detectadas por z-score robusto / IQR.")
    if not anom.empty:
        anom_show = anom.copy()
        anom_show["fecha"] = pd.to_datetime(anom_show["fecha"]).dt.strftime("%Y-%m-%d")
        st.dataframe(anom_show[["nivel", "fecha", "valor", "zscore", "z_outlier", "iqr_outlier"]].sort_values("zscore", ascending=False).head(50), width="stretch", hide_index=True)
else:
    st.caption("Sin anomalías registradas.")

# Tendencia y estacionalidad
st.subheader("Tendencia y descomposición estacional")
if not tendencia.empty:
    t = tendencia.copy()
    t["fecha"] = pd.to_datetime(t["fecha"])
    fig4 = go.Figure()
    fig4.add_trace(go.Scatter(x=t["fecha"], y=t["monto_real"], name="Costo real", line=dict(color="#bdc3c7", width=1)))
    fig4.add_trace(go.Scatter(x=t["fecha"], y=t["mm3"], name="MM3", line=dict(color=comun.COLORES["forecast"], width=2)))
    fig4.add_trace(go.Scatter(x=t["fecha"], y=t["mm6"], name="MM6", line=dict(color=comun.COLORES["azul"], width=2)))
    fig4.add_trace(go.Scatter(x=t["fecha"], y=t["mm12"], name="MM12", line=dict(color=comun.COLORES["desfavorable"], width=2.5)))
    comun.layout(fig4, 340, "Medias móviles 3/6/12 meses")
    st.plotly_chart(fig4, width="stretch")
    if "tendencia" in t.columns:
        fig5 = go.Figure()
        fig5.add_trace(go.Scatter(x=t["fecha"], y=t["tendencia"], name="Tendencia", line=dict(color=comun.COLORES["azul"], width=2)))
        fig5.add_trace(go.Scatter(x=t["fecha"], y=t["estacional"], name="Estacionalidad", line=dict(color=comun.COLORES["forecast"], width=2)))
        comun.layout(fig5, 300, "Componentes de la descomposición estacional")
        st.plotly_chart(fig5, width="stretch")
    yoy = t.dropna(subset=["yoy_pct"])
    if not yoy.empty:
        fig6 = px.bar(yoy, x="fecha", y="yoy_pct", color="yoy_pct", color_continuous_scale=["#1e8449", "#f7dc6f", "#c0392b"], labels={"yoy_pct": "YoY", "fecha": ""}, title="Variación año contra año")
        fig6.update_yaxes(tickformat=".1%")
        comun.layout(fig6, 300)
        st.plotly_chart(fig6, width="stretch")
comun.descargar_excel(top, "top_desviaciones")

