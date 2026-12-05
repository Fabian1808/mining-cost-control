# -*- coding: utf-8 -*-
"""2 · Presupuesto OPEX / CAPEX."""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))
import comun  # noqa: E402

st.set_page_config(page_title="Presupuesto OPEX/CAPEX", page_icon="💰", layout="wide")
comun.aplicar_css()

cubo = comun.leer("cubo_costos")
if cubo.empty:
    comun.sin_datos()
    st.stop()
f = comun.filtros_globales(cubo)
sub = comun.aplicar_filtros(cubo, f, hasta_mes=False)
sub = sub[sub["mes"] <= f["mes"]]
if sub.empty:
    st.warning("Sin presupuesto para los filtros seleccionados.")
    st.stop()

ppto_total = sub["monto_presupuesto_vigente"].sum()
ppto_ini = sub["monto_presupuesto_inicial"].sum()
opex = sub[sub["naturaleza"] == "OPEX"]["monto_presupuesto_vigente"].sum()
capex = sub[sub["naturaleza"] == "CAPEX"]["monto_presupuesto_vigente"].sum()

st.title("💰 Presupuesto OPEX y CAPEX")
st.caption("Formulación, versiones y estructura del presupuesto por área, categoría y WBS")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Presupuesto vigente", comun.usd(ppto_total))
c2.metric("OPEX", comun.usd(opex), comun.pct(opex / ppto_total) if ppto_total else None)
c3.metric("CAPEX", comun.usd(capex), comun.pct(capex / ppto_total) if ppto_total else None)
c4.metric("Variación vs inicial", comun.usd(ppto_total - ppto_ini), comun.pct((ppto_total - ppto_ini) / ppto_ini) if ppto_ini else None)

# Treemap
st.subheader("Treemap de presupuesto por área y categoría")
tree = sub.groupby(["area", "categoria"], as_index=False)["monto_presupuesto_vigente"].sum()
tree = tree[tree["monto_presupuesto_vigente"] > 0]
fig = px.treemap(tree, path=["area", "categoria"], values="monto_presupuesto_vigente", color="area", color_discrete_sequence=comun.PALETA)
fig.update_traces(textinfo="label+value+percent parent")
comun.layout(fig, 460)
st.plotly_chart(fig, width="stretch")

# Barras apiladas mensuales
st.subheader("Presupuesto mensual por área")
mensual = sub.groupby(["periodo", "area"], as_index=False)["monto_presupuesto_vigente"].sum()
fig2 = px.bar(mensual, x="periodo", y="monto_presupuesto_vigente", color="area", color_discrete_sequence=comun.PALETA, labels={"monto_presupuesto_vigente": "Presupuesto (US$)", "periodo": ""})
comun.layout(fig2, 380)
st.plotly_chart(fig2, width="stretch")

# Curva S
curva = sub.groupby("periodo", as_index=False).agg(ppto=("monto_presupuesto_vigente", "sum"), real=("monto_real", "sum"))
curva["ppto_acum"] = curva["ppto"].cumsum()
curva["real_acum"] = curva["real"].cumsum()
fig3 = go.Figure()
fig3.add_trace(go.Scatter(x=curva["periodo"], y=curva["ppto_acum"], name="Ppto acumulado", fill="tozeroy", line=dict(color=comun.COLORES["presupuesto"], width=2)))
fig3.add_trace(go.Scatter(x=curva["periodo"], y=curva["real_acum"], name="Real acumulado", line=dict(color=comun.COLORES["real"], width=2.5)))
comun.layout(fig3, 340, "Curva S acumulada (US$)")
st.plotly_chart(fig3, width="stretch")

# Inicial vs vigente
st.subheader("Presupuesto inicial vs vigente")
comp = sub.groupby("area", as_index=False).agg(inicial=("monto_presupuesto_inicial", "sum"), vigente=("monto_presupuesto_vigente", "sum"))
comp = comp.melt(id_vars="area", var_name="Versión", value_name="Monto")
fig4 = px.bar(comp, x="area", y="Monto", color="Versión", barmode="group", color_discrete_sequence=[comun.COLORES["gris"], comun.COLORES["azul"]], labels={"area": ""})
comun.layout(fig4, 340)
st.plotly_chart(fig4, width="stretch")

# Detalle por WBS / CAPEX
st.subheader("CAPEX por proyecto (WBS)")
capex_df = sub[sub["naturaleza"] == "CAPEX"].groupby(["nombre_proyecto", "tipo_wbs"], as_index=False)["monto_presupuesto_vigente"].sum().sort_values("monto_presupuesto_vigente", ascending=False)
st.dataframe(capex_df.rename(columns={"nombre_proyecto": "Proyecto", "tipo_wbs": "Tipo", "monto_presupuesto_vigente": "Presupuesto"}), width="stretch", hide_index=True)
comun.descargar_excel(sub, "presupuesto_detalle")

