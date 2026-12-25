# Texto para LinkedIn y sección “Proyectos”

> Todos los datos del proyecto son sintéticos. Antes de publicar, reemplaza
> Añade la URL pública de Streamlit Cloud cuando esté desplegada. El repositorio ya está enlazado.
> de GitHub. La guía está en [`guia_despliegue.md`](guia_despliegue.md).

---

## 1. Post principal (≈180 palabras)

¿Cómo se controla el costo de una mina subterránea cuando el presupuesto se queda
corto y el año sigue?

Construí un proyecto end-to-end que responde esa pregunta con datos sintéticos
reproducibles (seed=42) de una unidad minera ficticia: **UM-ANDINA**.

El sistema genera **456,838 registros**, construye un cubo de **71,280 filas**,
formula el presupuesto 2027, compara **4 métodos de forecast**, calcula costos
unitarios y cash cost, valora contratistas y evalúa **5 proyectos** con VAN, TIR,
payback, tornado y **25,000 escenarios Monte Carlo**.

Algunos hallazgos del caso:
📌 Materiales y repuestos explican el **59 %** de la desviación YTD.
📌 El cierre 2026 se proyecta **2.16 %** sobre presupuesto.
📌 El forecast basado en drivers tiene **MAPE 2.16 %** vs. 14.19 % del run-rate.
📌 Solo **3 de 5 proyectos** crean valor con el WACC de 12 %.

Stack: Python · pandas · DuckDB · statsmodels · scikit-learn · Streamlit · Plotly ·
Excel · PowerPoint · pytest.

El proyecto incluye dashboard de 10 páginas, reportes para comité, diccionario de
datos con equivalencias SAP y 10 preguntas de entrevista con respuestas.

Demo: https://mining-cost-control-cpvrkxwkx7hgxtdbi5eir2.streamlit.app/
Repositorio: https://github.com/Fabian1808/mining-cost-control

#CostosMineros #Presupuestos #Forecast #BusinessIntelligence #Python

---

## 2. Versión corta (≈90 palabras)

Un proyecto para mostrar cómo se gestionan costos mineros de punta a punta:
datos sintéticos → cubo → presupuesto → forecast → control → contratistas →
evaluación de proyectos → dashboard y reportes.

**456,838 registros**, **10 páginas de dashboard**, **4 métodos de forecast**,
**43 tests** y un caso con hallazgos concretos: materiales explican el 59 % de la
desviación, el cierre 2026 se proyecta +2.16 % y solo 3 de 5 proyectos crean valor.

Python · DuckDB · Streamlit · Plotly · statsmodels · scikit-learn.

Demo: https://mining-cost-control-cpvrkxwkx7hgxtdbi5eir2.streamlit.app/
Repositorio: https://github.com/Fabian1808/mining-cost-control

#CostosMineros #Presupuestos #Forecast #BusinessIntelligence #Python

---

## 3. Sección “Proyectos” del perfil

**Sistema de Control de Costos, Presupuestos y Forecast — UM-ANDINA (proyecto de portafolio)**

Diseñé y construí un sistema completo de gestión de costos para una mina subterránea
polimetálica ficticia, con datos 100 % sintéticos y reproducibles. El proyecto cubre
el ciclo completo: generación de datos (456,838 registros), modelo dimensional y cubo
en DuckDB (71,280 filas), formulación de presupuesto OPEX/CAPEX 2027 (US$ 115.84 M),
suplementos y transferencias, forecast con backtesting (MAPE 2.16 %), control mensual
con waterfall y semáforo, costos unitarios (US$ 148.72/t; cash cost US$ 750/oz),
valorización de 25 contratistas, evaluación económica de 5 proyectos (VAN/TIR/payback,
tornado y Monte Carlo) y dashboard interactivo de 10 páginas en Streamlit.

**Resultados destacados:** identifiqué que materiales y repuestos explican el 59 % de
la desviación YTD; proyecté el cierre 2026 en US$ 112.24 M (+2.16 % vs. presupuesto);
y prioricé 3 proyectos con VAN conjunto de US$ 4.18 M bajo una restricción de CAPEX
de US$ 15 M.

**Herramientas:** Python, pandas, numpy, DuckDB, statsmodels, scikit-learn, Streamlit,
Plotly, XlsxWriter, python-pptx, pytest.

**Demo:** https://mining-cost-control-cpvrkxwkx7hgxtdbi5eir2.streamlit.app/ · **Repositorio:** https://github.com/Fabian1808/mining-cost-control

---

## 4. Guion para carrusel (6 slides)

1. **Portada:** “¿Cómo se controlan US$ 110 M de costos mineros?” — UM-ANDINA.
2. **Problema:** presupuesto vs. realidad; 3 preguntas del comité.
3. **Arquitectura:** YAML → datos → cubo → análisis → dashboard/reportes.
4. **Hallazgo 1:** materiales + repuestos = 59 % de la desviación; waterfall.
5. **Hallazgo 2:** forecast driver-based MAPE 2.16 %; cierre +2.16 %.
6. **Decisión:** 3 proyectos aprobados, VAN 4.18 M; cierre y contacto.

---

## 5. Consejos de publicación

- Publicar martes o miércoles entre 8:00 y 10:00 (hora local).
- Incluir 2–3 capturas del dashboard (no más) y un GIF de 15–20 segundos.
- Etiquetar solo herramientas y temas; evitar etiquetar personas sin permiso.
- Responder los primeros comentarios con una explicación técnica breve.
- Mantener el enlace al repositorio en el primer comentario si el alcance del post
  se reduce.
- Aclarar siempre que los datos son sintéticos: la transparencia genera confianza.
