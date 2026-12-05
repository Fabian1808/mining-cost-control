# -*- coding: utf-8 -*-
"""1 · Resumen Ejecutivo."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))
import comun  # noqa: E402

st.set_page_config(page_title="Resumen Ejecutivo", page_icon="📊", layout="wide")
comun.aplicar_css()

base = comun.cargar_base()
cubo = base["cubo_costos"]
if cubo.empty:
    comun.sin_datos()
    st.stop()

f = comun.filtros_globales(cubo)
sub = comun.aplicar_filtros(cubo, f, hasta_mes=True)
sub_anual = comun.aplicar_filtros(cubo, f, hasta_mes=False)
if sub.empty:
    st.warning("No hay datos para los filtros seleccionados.")
    st.stop()

real = sub["monto_real"].sum()
ppto = sub["monto_presupuesto_vigente"].sum()
# El cierre proyectado requiere los 12 meses del año, no solo el corte YTD.
forecast = sub_anual["forecast_cierre"].sum()
ppto_anual = sub_anual["monto_presupuesto_vigente"].sum()
# Para la vista sin filtros se usa el cierre del modelo de forecast (Fase 4),
# que es más preciso que la aproximación presupuesto × desempeño del cubo.
sin_filtros = not (f["areas"] or f["categorias"] or f["naturaleza"] or f["centros_costo"])
ruta_cierre = comun.RUTA_PROCESSED / "forecast_cierre_2026.json"
if sin_filtros and f["anio"] == 2026 and f["mes"] == 10 and ruta_cierre.exists():
    cierre = json.loads(ruta_cierre.read_text(encoding="utf-8"))
    forecast = float(cierre["cierre_proyectado"])
    ppto_anual = float(cierre["presupuesto_2026"])
t = sub.groupby("mes")["t_tratadas"].max().sum()
oz = sub.groupby("mes")["au_eq_oz"].max().sum()
cash = sub[(sub["categoria"] != "Depreciación") & (sub["naturaleza"] != "CAPEX")]["monto_real"].sum()
desvio = real / ppto - 1 if ppto else None

st.title("📊 Resumen Ejecutivo")
st.caption(f"Corte: {f['anio']}-{f['mes']:02d} · Real vs Presupuesto vs Forecast")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Costo real YTD", comun.usd(real), f"{comun.pct(desvio)} vs ppto")
c2.metric("Presupuesto YTD", comun.usd(ppto))
c3.metric("Costo unitario", f"US$ {real/t:,.2f}/t" if t else "–", f"{t:,.0f} t")
c4.metric("Cash cost", f"US$ {cash/oz:,.0f}/oz" if oz else "–", "sin depr./CAPEX")
c5.metric("Cierre proyectado", comun.usd(forecast), f"{comun.pct(forecast/ppto_anual-1) if ppto_anual else '–'} vs ppto")

# Serie mensual real vs presupuesto
mensual = (
    sub_anual.groupby(["mes", "periodo"], as_index=False)
    .agg(real=("monto_real", "sum"), ppto=("monto_presupuesto_vigente", "sum"), forecast=("forecast_cierre", "sum"))
    .sort_values("mes")
)
fig = go.Figure()
fig.add_trace(go.Bar(x=mensual["periodo"], y=mensual["real"], name="Real", marker_color=comun.COLORES["real"]))
fig.add_trace(go.Scatter(x=mensual["periodo"], y=mensual["ppto"], name="Presupuesto", line=dict(color=comun.COLORES["presupuesto"], width=2, dash="dash")))
fig.add_trace(go.Scatter(x=mensual["periodo"], y=mensual["forecast"], name="Forecast cierre", line=dict(color=comun.COLORES["forecast"], width=2)))
comun.layout(fig, 380, "Evolución mensual del costo (US$)")
st.plotly_chart(fig, width="stretch")

# Semáforo por área
area = (
    sub.groupby("area", as_index=False)
    .agg(real=("monto_real", "sum"), ppto=("monto_presupuesto_vigente", "sum"))
)
area["desvio_pct"] = area["real"] / area["ppto"].replace(0, pd.NA) - 1
area["semaforo"] = area["desvio_pct"].map(lambda x: "Verde" if abs(x) <= 0.03 else ("Ámbar" if abs(x) <= 0.08 else "Rojo"))
color_map = {"Verde": comun.COLORES["verde"], "Ámbar": comun.COLORES["ambar"], "Rojo": comun.COLORES["rojo"]}

col1, col2 = st.columns([1.2, 1])
with col1:
    st.subheader("Semáforo por área")
    area_show = area.sort_values("desvio_pct", ascending=False).copy()
    area_show["Real"] = area_show["real"].map(comun.usd)
    area_show["Presupuesto"] = area_show["ppto"].map(comun.usd)
    area_show["Desvío"] = area_show["desvio_pct"].map(comun.pct)
    st.dataframe(
        area_show[["area", "Real", "Presupuesto", "Desvío", "semaforo"]].rename(columns={"area": "Área", "semaforo": "Semáforo"}),
        width="stretch",
        hide_index=True,
    )
with col2:
    st.subheader("Ejecución por área")
    fig2 = px.bar(
        area.sort_values("real", ascending=True), x="real", y="area", orientation="h",
        color="semaforo", color_discrete_map=color_map, labels={"real": "Real YTD", "area": ""},
    )
    comun.layout(fig2, 360)
    st.plotly_chart(fig2, width="stretch")

# Top alertas
st.subheader("Top 5 alertas de desviación (YTD)")
control = comun.cargar_control(f["anio"], f["mes"])
top = control["top_desviaciones"]
if not top.empty:
    top5 = top[top["tipo"] == "Desfavorable"].head(5).copy()
    top5["Desviación"] = top5["desviacion"].map(comun.usd)
    top5["Desvío %"] = top5["desviacion_pct"].map(comun.pct)
    st.dataframe(top5[["area", "centro_costo", "elemento", "Desviación", "Desvío %"]], width="stretch", hide_index=True)
else:
    st.caption("Sin alertas para el corte seleccionado.")

# Sparklines por área (mini tendencias)
st.subheader("Mini-tendencias por área")
areas_top = area.sort_values("real", ascending=False)["area"].head(4).tolist()
cols = st.columns(len(areas_top)) if areas_top else []
for col, area_nombre in zip(cols, areas_top):
    g = sub[sub["area"] == area_nombre].groupby("mes", as_index=False).agg(real=("monto_real", "sum"), ppto=("monto_presupuesto_vigente", "sum"))
    fig3 = go.Figure()
    fig3.add_trace(go.Scatter(x=g["mes"], y=g["real"], mode="lines+markers", line=dict(color=comun.COLORES["real"], width=2), name="Real"))
    fig3.add_trace(go.Scatter(x=g["mes"], y=g["ppto"], mode="lines", line=dict(color=comun.COLORES["presupuesto"], width=1.5, dash="dot"), name="Ppto"))
    fig3.update_layout(height=150, margin=dict(l=5, r=5, t=25, b=5), showlegend=False, title=dict(text=area_nombre, font=dict(size=11)))
    col.plotly_chart(fig3, width="stretch")

comun.descargar_excel(area, "resumen_ejecutivo_area")

