# -*- coding: utf-8 -*-
"""4 · Forecast."""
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

st.set_page_config(page_title="Forecast", page_icon="🔮", layout="wide")
comun.aplicar_css()

serie = comun.leer("forecast_serie_2026")
metricas = comun.leer("forecast_metricas")
comparacion = comun.leer("forecast_comparacion_metodos_2026")
if serie.empty:
    comun.sin_datos("Ejecuta `python -m src.forecast`.")
    st.stop()

st.title("🔮 Forecast de cierre 2026")
st.caption("Real ene–oct + proyección nov–dic · 4 métodos con backtesting y bandas de incertidumbre")

ruta_resumen = comun.RUTA_PROCESSED / "forecast_cierre_2026.json"
resumen = {}
if ruta_resumen.exists():
    resumen = json.loads(ruta_resumen.read_text(encoding="utf-8"))

c1, c2, c3, c4 = st.columns(4)
c1.metric("Real YTD", comun.usd(resumen.get("real_ytd", serie["monto_real"].sum())))
c2.metric("Cierre proyectado", comun.usd(resumen.get("cierre_proyectado", serie["forecast_base"].sum())))
c3.metric("Brecha vs presupuesto", comun.usd(resumen.get("brecha_vs_presupuesto")), comun.pct(resumen.get("brecha_vs_presupuesto_pct")))
c4.metric("Variación vs 2025", comun.pct(resumen.get("variacion_vs_2025_pct")))

# Agregado mensual
mensual = serie.groupby(["mes", "fecha"], as_index=False).agg(
    real=("monto_real", "sum"),
    ppto=("monto_presupuesto", "sum"),
    base=("forecast_base", "sum"),
    optimista=("forecast_optimista", "sum"),
    pesimista=("forecast_pesimista", "sum"),
).sort_values("mes")

# El real solo existe hasta el mes de corte; los meses futuros se dejan en
# blanco para que la línea no caiga artificialmente a cero.
mes_cierre = int(resumen.get("mes_cierre", 10))
mensual["real_graf"] = mensual["real"].where(mensual["mes"] <= mes_cierre)

fig = go.Figure()
fig.add_trace(go.Scatter(x=mensual["fecha"], y=mensual["pesimista"], line=dict(width=0), showlegend=False, hoverinfo="skip"))
fig.add_trace(go.Scatter(x=mensual["fecha"], y=mensual["optimista"], fill="tonexty", fillcolor="rgba(230,126,34,0.18)", line=dict(width=0), name="Banda 80%"))
fig.add_trace(go.Scatter(x=mensual["fecha"], y=mensual["real_graf"], name="Real", mode="lines+markers", line=dict(color=comun.COLORES["real"], width=3), connectgaps=False))
fig.add_trace(go.Scatter(x=mensual["fecha"], y=mensual["base"], name="Forecast base", mode="lines+markers", line=dict(color=comun.COLORES["forecast"], width=2.5)))
fig.add_trace(go.Scatter(x=mensual["fecha"], y=mensual["ppto"], name="Presupuesto", line=dict(color=comun.COLORES["presupuesto"], width=2, dash="dash")))
comun.layout(fig, 420, "Real + Forecast + Presupuesto 2026 (US$)")
fig.update_xaxes(tickformat="%Y-%m", dtick="M1")
st.plotly_chart(fig, width="stretch")

col1, col2 = st.columns([1, 1])
with col1:
    st.subheader("Comparación de métodos (nov–dic)")
    if not comparacion.empty:
        comp = comparacion.groupby(["mes", "metodo"], as_index=False)["monto_forecast"].sum()
        fig2 = px.bar(comp, x="mes", y="monto_forecast", color="metodo", barmode="group", color_discrete_sequence=comun.PALETA, labels={"monto_forecast": "Forecast US$", "mes": "Mes", "metodo": "Método"})
        comun.layout(fig2, 360)
        st.plotly_chart(fig2, width="stretch")
    else:
        st.caption("Sin comparación de métodos.")
with col2:
    st.subheader("Backtesting: MAPE por método")
    if not metricas.empty:
        m = metricas[metricas["categoria"] != "TOTAL"].groupby("metodo", as_index=False)["mape"].mean().sort_values("mape")
        fig3 = px.bar(m, x="metodo", y="mape", color="metodo", color_discrete_sequence=comun.PALETA, labels={"mape": "MAPE", "metodo": ""})
        fig3.update_yaxes(tickformat=".1%")
        comun.layout(fig3, 360)
        st.plotly_chart(fig3, width="stretch")
    else:
        st.caption("Sin métricas de backtesting.")

st.subheader("Cierre proyectado por categoría")
cat = serie.groupby("categoria", as_index=False).agg(
    real_ytd=("monto_real", "sum"),
    forecast_nov_dic=("forecast_base", "sum"),
    presupuesto=("monto_presupuesto", "sum"),
    metodo=("metodo", "last"),
)
cat["cierre"] = cat["real_ytd"] + cat["forecast_nov_dic"]
cat["brecha_vs_ppto"] = cat["cierre"] - cat["presupuesto"]
cat["brecha_pct"] = cat["brecha_vs_ppto"] / cat["presupuesto"].replace(0, pd.NA)
cat = cat.sort_values("cierre", ascending=False)
vista = cat.copy()
for c in ["real_ytd", "forecast_nov_dic", "presupuesto", "cierre", "brecha_vs_ppto"]:
    vista[c] = vista[c].map(comun.usd)
vista["brecha_pct"] = vista["brecha_pct"].map(comun.pct)
st.dataframe(vista[["categoria", "metodo", "real_ytd", "forecast_nov_dic", "cierre", "presupuesto", "brecha_vs_ppto", "brecha_pct"]], width="stretch", hide_index=True)
comun.descargar_excel(cat, "forecast_cierre_categoria")

st.subheader("Métricas de error por categoría")
if not metricas.empty:
    tabla = metricas[metricas["metodo"].isin(["driver_based", "presupuesto_restante", "holt_winters", "run_rate_3m"])].copy()
    tabla["mape"] = tabla["mape"].map(comun.pct)
    tabla["wape"] = tabla["wape"].map(comun.pct)
    tabla["sesgo_pct"] = tabla["sesgo_pct"].map(comun.pct)
    st.dataframe(tabla[["categoria", "metodo", "mape", "wape", "sesgo_pct", "rmse_usd"]].sort_values(["categoria", "mape"]), width="stretch", hide_index=True)

