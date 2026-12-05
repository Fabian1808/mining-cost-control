# -*- coding: utf-8 -*-
"""5 · Costos Unitarios."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))
import comun  # noqa: E402

st.set_page_config(page_title="Costos Unitarios", page_icon="🧮", layout="wide")
comun.aplicar_css()

cubo = comun.leer("cubo_costos")
resumen = comun.leer("control_costos_unitarios")
mensual = comun.leer("control_costos_unitarios_mensual")
if cubo.empty or resumen.empty:
    comun.sin_datos("Ejecuta `python -m src.control_costos`.")
    st.stop()

f = comun.filtros_globales(cubo)
sub = comun.aplicar_filtros(cubo, f, hasta_mes=True)
if sub.empty:
    st.warning("Sin datos para los filtros seleccionados.")
    st.stop()

st.title("🧮 Costos Unitarios")
st.caption("US$/t tratada, US$/oz Au-eq, cash cost y estructura fijo/variable")

kpis = resumen[resumen["nivel"] == "KPI"].set_index("nombre")["monto_real"].to_dict()
c1, c2, c3, c4 = st.columns(4)
c1.metric("US$/t tratada", f"US$ {kpis.get('costo_unitario_total_usd_t', 0):,.2f}")
c2.metric("US$/oz Au-eq", f"US$ {kpis.get('costo_unitario_oz_au_eq', 0):,.0f}")
c3.metric("Cash cost", f"US$ {kpis.get('cash_cost_usd_oz', 0):,.0f}/oz")
c4.metric("US$/m avanzado", f"US$ {kpis.get('costo_unitario_m_avance', 0):,.0f}")

# US$/t por proceso (barras apiladas por mes)
if not mensual.empty:
    mensual = mensual[(mensual["anio"] == f["anio"]) & (mensual["mes"] <= f["mes"])]
    total_t = mensual.groupby("periodo")["t_tratadas"].max()
    mensual["costo_unitario_proceso"] = mensual.apply(
        lambda r: r["monto_real"] / total_t.get(r["periodo"], pd.NA) if total_t.get(r["periodo"]) else pd.NA, axis=1
    )
    # Para que la leyenda sea legible se muestran los 9 procesos de mayor
    # costo y el resto se agrupa en "Otros".
    top_procesos = mensual.groupby("proceso")["monto_real"].sum().nlargest(9).index
    mensual["proceso_graf"] = mensual["proceso"].where(mensual["proceso"].isin(top_procesos), "Otros")
    plot_df = (
        mensual.groupby(["periodo", "mes", "proceso_graf"], as_index=False)["monto_real"].sum()
        .merge(total_t.rename("t_total"), left_on="periodo", right_index=True)
    )
    plot_df["costo_unitario_proceso"] = plot_df["monto_real"] / plot_df["t_total"]
    fig = px.bar(plot_df, x="periodo", y="costo_unitario_proceso", color="proceso_graf", color_discrete_sequence=comun.PALETA, color_discrete_map={"Otros": "#bdc3c7"}, labels={"costo_unitario_proceso": "US$/t", "periodo": "", "proceso_graf": "Proceso"})
    comun.layout(fig, 440, "US$/t por proceso y mes")
    # Leyenda dentro del área de trazado (arriba a la derecha) y un 18 % de
    # holgura vertical para que no tape las barras ni el título.
    fig.update_layout(legend=dict(orientation="h", yanchor="top", y=0.99, xanchor="right", x=1, font=dict(size=9)), legend_title_text="")
    tope = plot_df.groupby("periodo")["costo_unitario_proceso"].sum().max()
    fig.update_yaxes(range=[0, tope * 1.18])
    st.plotly_chart(fig, width="stretch")

# Evolución mensual total
if not mensual.empty:
    tot = mensual.groupby(["periodo", "mes"], as_index=False).agg(monto=("monto_real", "sum"), t=("t_tratadas", "max")).sort_values("mes")
    tot["usd_t"] = tot["monto"] / tot["t"]
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=tot["periodo"], y=tot["usd_t"], mode="lines+markers", name="US$/t", line=dict(color=comun.COLORES["real"], width=3)))
    comun.layout(fig2, 320, "Evolución del costo unitario total (US$/t)")
    st.plotly_chart(fig2, width="stretch")

# Fijo vs variable
col1, col2 = st.columns(2)
with col1:
    fv = resumen[resumen["nivel"] == "Fijo/Variable"]
    if not fv.empty:
        fig3 = px.pie(fv, names="nombre", values="monto_real", hole=0.55, color_discrete_sequence=[comun.COLORES["azul"], comun.COLORES["forecast"]], title="Estructura fijo vs variable")
        fig3.update_traces(textinfo="label+percent")
        comun.layout(fig3, 360)
        st.plotly_chart(fig3, width="stretch")
with col2:
    proc = resumen[resumen["nivel"] == "Proceso"].sort_values("monto_real", ascending=False).head(8)
    if not proc.empty:
        fig4 = px.bar(proc, x="costo_unitario_usd_t", y="nombre", orientation="h", color="costo_unitario_usd_t", color_continuous_scale="Blues", labels={"costo_unitario_usd_t": "US$/t", "nombre": ""}, title="Costo unitario por proceso")
        comun.layout(fig4, 360)
        st.plotly_chart(fig4, width="stretch")

# KPIs adicionales
st.subheader("Otros indicadores unitarios")
kpi_df = resumen[resumen["nivel"] == "KPI"].copy()
etiquetas = {
    "costo_unitario_total_usd_t": "US$/t tratada",
    "costo_unitario_oz_au_eq": "US$/oz Au-eq",
    "cash_cost_usd_oz": "Cash cost US$/oz",
    "costo_unitario_m_avance": "US$/m avanzado",
    "costo_unitario_m3_relleno": "US$/m³ relleno",
    "costo_unitario_m_perforado": "US$/m perforado",
}
kpi_df["Indicador"] = kpi_df["nombre"].map(etiquetas)
kpi_df["Valor"] = kpi_df.apply(lambda r: f"US$ {r['monto_real']:,.2f}", axis=1)
st.dataframe(kpi_df[["Indicador", "Valor"]], width="stretch", hide_index=True)
comun.descargar_excel(resumen, "costos_unitarios")

