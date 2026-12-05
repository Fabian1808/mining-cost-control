# -*- coding: utf-8 -*-
"""Home.py – Portada del dashboard UM-ANDINA (Fase 8)."""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.append(str(Path(__file__).resolve().parent))
import comun  # noqa: E402

st.set_page_config(page_title="UM-ANDINA · Control de Costos", page_icon="⛏️", layout="wide")
comun.aplicar_css()

st.title("⛏️ UM-ANDINA · Control de Costos, Presupuestos y Forecast")
st.caption("Unidad Minera Ficticia Andina · Mina subterránea polimetálica · Datos 100 % sintéticos (seed=42)")

cubo = comun.leer("cubo_costos")
if cubo.empty:
    comun.sin_datos()
    st.stop()

f = comun.filtros_globales(cubo, mostrar=False)
sub = comun.aplicar_filtros(cubo, {**f, "anio": 2026, "mes": 10}, hasta_mes=True)

real = sub["monto_real"].sum()
ppto = sub["monto_presupuesto_vigente"].sum()
t = sub.groupby("mes")["t_tratadas"].max().sum()
oz = sub.groupby("mes")["au_eq_oz"].max().sum()
cash = sub[(sub["categoria"] != "Depreciación") & (sub["naturaleza"] != "CAPEX")]["monto_real"].sum()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Costo real YTD 2026", comun.usd(real), f"{comun.pct(real/ppto-1)} vs presupuesto")
col2.metric("Costo unitario", f"US$ {real/t:,.2f}/t" if t else "–", f"{t:,.0f} t tratadas")
col3.metric("Cash cost", f"US$ {cash/oz:,.0f}/oz Au-eq" if oz else "–", "sin depr./CAPEX")
col4.metric("Ejecución presupuestal", comun.pct(real/ppto), f"Ppto: {comun.usd(ppto)}")

st.markdown("---")
st.subheader("¿Qué demuestra este proyecto?")
st.markdown(
    """
Este dashboard es la capa de visualización de un sistema completo en Python que reproduce el trabajo de un
**Analista de Costos y Presupuestos de una unidad minera**:

| Módulo | Qué resuelve |
|---|---|
| **Datos sintéticos** | 456,838 filas reproducibles: real diario tipo SAP CO, presupuesto mensual, forecast, producción, RRHH, equipos y contratistas. |
| **Modelo dimensional** | Esquema estrella + cubo mensual por año, mes, centro de costo, elemento y WBS; base DuckDB. |
| **Presupuesto OPEX/CAPEX** | Formulación por drivers, versiones Aprobado/Revisado/Propuesta, suplementos y transferencias. |
| **Forecast** | 4 métodos, backtesting MAPE/RMSE, bandas de incertidumbre y cierre proyectado. |
| **Control de costos** | Waterfall volumen/precio/eficiencia, costos unitarios, cash cost, productividad y anomalías. |
| **Contratistas** | Valorización metrado × PU, penalidades, retenciones, provisiones y ranking. |
| **Evaluación económica** | VAN, TIR, payback, sensibilidad tornado, Monte Carlo y priorización bajo CAPEX. |
| **Reportes** | Excel mensual y PowerPoint para comité de costos. |

Usa el menú lateral para navegar por las **10 páginas** del dashboard.
    """
)

st.subheader("Arquitectura del pipeline")
st.code(
    """config/parametros.yaml
        │
        ├── src/generar_datos.py      → data/raw/*.parquet (456k filas)
        ├── src/modelo_datos.py       → data/processed/cubo_costos.parquet + DuckDB
        ├── src/presupuesto.py        → formulación 2027 + presupuesto vigente
        ├── src/forecast.py           → 4 métodos + backtesting + cierre 2026
        ├── src/control_costos.py     → waterfall, US$/t, drivers, anomalías
        ├── src/contratistas.py       → valorización y ranking
        ├── src/evaluacion_economica.py → VAN/TIR/Monte Carlo
        ├── src/reportes.py           → Excel + PowerPoint
        └── app/                      → este dashboard Streamlit + Plotly""",
    language="text",
)

st.subheader("Principales hallazgos del dataset")
st.info(
    "1) El costo unitario YTD 2026 es ≈ US$ 148.7/t tratada, con cash cost ≈ US$ 750/oz Au-eq. "
    "2) El cierre 2026 se proyecta en ≈ US$ 112.2 M, +2.2 % sobre el presupuesto. "
    "3) Combustibles y sostenimiento explican la mayor parte de las desviaciones desfavorables. "
    "4) La renegociación de transporte genera un ahorro visible desde jul-2025. "
    "5) El proyecto de cambio de flota tiene el mayor VAN; la ampliación de relleno requiere revisión."
)

st.markdown("---")
st.caption("Para regenerar todo: `python run_all.py` · Para abrir el dashboard: `streamlit run app/Home.py`")

