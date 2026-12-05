# -*- coding: utf-8 -*-
"""10 · Suplementos y Transferencias."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))
import comun  # noqa: E402

st.set_page_config(page_title="Suplementos y Transferencias", page_icon="🔁", layout="wide")
comun.aplicar_css()

cubo = comun.leer("cubo_costos")
mov = comun.leer("fact_movimientos_presupuesto", "raw")
vigente = comun.leer("presupuesto_vigente_2027")
dim_cc = comun.leer("dim_centro_costo", "raw")
if mov.empty:
    comun.sin_datos("Ejecuta `python -m src.generar_datos`.")
    st.stop()

f = comun.filtros_globales(cubo)
sub = mov[mov["anio"] == f["anio"]].copy()
aprobados = sub[sub["estado"] == "Aprobado"]

st.title("🔁 Suplementos y Transferencias Presupuestales")
st.caption("Trazabilidad de movimientos, presupuesto inicial → vigente y Sankey entre áreas")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Movimientos del año", len(sub))
c2.metric("Suplementos aprobados", comun.usd(aprobados[aprobados["tipo"] == "Suplemento"]["monto"].sum()))
c3.metric("Reducciones aprobadas", comun.usd(aprobados[aprobados["tipo"] == "Reducción"]["monto"].sum()))
c4.metric("Transferencias aprobadas", comun.usd(aprobados[aprobados["tipo"] == "Transferencia"]["monto"].sum()))

# Sankey de transferencias entre áreas
st.subheader("Sankey de transferencias entre áreas")
cc_area = dim_cc.set_index("id_cc")["area"].to_dict()
trans = aprobados[aprobados["tipo"] == "Transferencia"].copy()
trans["area_origen"] = trans["cc_origen"].map(cc_area)
trans["area_destino"] = trans["cc_destino"].map(cc_area)
trans = trans.dropna(subset=["area_origen", "area_destino"])
if not trans.empty:
    flujo = trans.groupby(["area_origen", "area_destino"], as_index=False)["monto"].sum()
    areas = sorted(set(flujo["area_origen"]).union(set(flujo["area_destino"])))
    idx = {a: i for i, a in enumerate(areas)}
    fig = go.Figure(go.Sankey(
        node=dict(label=areas, pad=18, thickness=16, color=comun.PALETA[:len(areas)]),
        link=dict(
            source=[idx[a] for a in flujo["area_origen"]],
            target=[idx[a] for a in flujo["area_destino"]],
            value=flujo["monto"].tolist(),
            color="rgba(31,78,121,0.25)",
        ),
    ))
    comun.layout(fig, 420, "Transferencias aprobadas (US$)")
    st.plotly_chart(fig, width="stretch")
else:
    st.caption("Sin transferencias aprobadas para el año seleccionado.")

# Movimientos por mes y tipo
col1, col2 = st.columns(2)
with col1:
    st.subheader("Movimientos por mes y tipo")
    m = sub.groupby(["periodo", "tipo"], as_index=False)["monto"].sum()
    fig2 = px.bar(m, x="periodo", y="monto", color="tipo", barmode="stack", color_discrete_sequence=comun.PALETA, labels={"monto": "Monto US$", "periodo": ""})
    comun.layout(fig2, 340)
    st.plotly_chart(fig2, width="stretch")
with col2:
    st.subheader("Presupuesto inicial → vigente")
    if not vigente.empty:
        v = vigente.groupby("area", as_index=False).agg(inicial=("presupuesto_inicial", "sum"), vigente=("presupuesto_vigente", "sum"))
        v = v.melt(id_vars="area", var_name="Concepto", value_name="Monto")
        fig3 = px.bar(v, x="area", y="Monto", color="Concepto", barmode="group", color_discrete_sequence=[comun.COLORES["gris"], comun.COLORES["azul"]], labels={"area": ""})
        comun.layout(fig3, 340)
        st.plotly_chart(fig3, width="stretch")
    else:
        st.caption("Ejecuta `python -m src.presupuesto --anio 2027` para generar el presupuesto vigente.")

# Tabla de movimientos
st.subheader("Detalle y trazabilidad")
filtro_tipo = st.multiselect("Tipo de movimiento", sorted(sub["tipo"].unique()), default=sorted(sub["tipo"].unique()))
filtro_estado = st.multiselect("Estado", sorted(sub["estado"].unique()), default=sorted(sub["estado"].unique()))
det = sub[sub["tipo"].isin(filtro_tipo) & sub["estado"].isin(filtro_estado)].copy()
det["Monto"] = det["monto"].map(comun.usd)
det["cc_origen"] = det["cc_origen"].fillna("–")
det["cc_destino"] = det["cc_destino"].fillna("–")
st.dataframe(det[["id_movimiento", "fecha", "tipo", "cc_origen", "cc_destino", "Monto", "justificacion", "aprobador", "estado"]].sort_values("fecha", ascending=False).head(200), width="stretch", hide_index=True)

# Validación
ruta_val = comun.RUTA_PROCESSED / "validacion_movimientos_2027.json"
if ruta_val.exists():
    val = json.loads(ruta_val.read_text(encoding="utf-8"))
    st.subheader("Validaciones del módulo")
    st.success("Validaciones OK: transferencias netas = 0, montos positivos, origen/destino completos.") if val.get("ok") else st.error("Hay validaciones pendientes.")
    st.json(val, expanded=False)
comun.descargar_excel(det, "movimientos_presupuestales")

