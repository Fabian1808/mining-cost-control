# Sistema de Control de Costos, Presupuestos y Forecast — UM-ANDINA

> Proyecto de portafolio de **Analista de Costos y Presupuestos — Unidad Minera**.
> Simula de punta a punta la gestión de costos de una mina subterránea polimetálica peruana:
> presupuesto OPEX/CAPEX, forecast, control mensual, costos unitarios, contratistas,
> evaluación económica de proyectos, dashboard BI y reportes para comité.

**⚠️ Todos los datos son 100 % sintéticos y ficticios.** La “Unidad Minera Ficticia Andina
(UM-ANDINA)” no existe. El proyecto no contiene información de ninguna empresa real.
La generación usa `numpy.random` con `seed=42`, por lo que los resultados son reproducibles.

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.50%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![CI](https://github.com/Fabian1808/mining-cost-control/actions/workflows/ci.yml/badge.svg)](https://github.com/Fabian1808/mining-cost-control/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**Código fuente:** [github.com/Fabian1808/mining-cost-control](https://github.com/Fabian1808/mining-cost-control)

**Demo pública:** [abrir dashboard en Streamlit](https://mining-cost-control-cpvrkxwkx7hgxtdbi5eir2.streamlit.app/)

También puedes ejecutar el dashboard localmente en tres comandos (ver §6) o revisar las
[capturas reales del tablero](docs/capturas/). La guía de despliegue paso a paso está en
[`docs/guia_despliegue.md`](docs/guia_despliegue.md).

---

## 1. Problema de negocio

Una unidad minera subterránea de ~2,000 t/día necesita responder cada mes preguntas como:

- ¿Cuánto hemos gastado versus el presupuesto vigente y por qué?
- ¿Cómo cerraremos el año si mantenemos la tendencia actual?
- ¿Qué áreas, centros de costo y elementos explican la desviación?
- ¿Cuál es nuestro costo unitario (US$/t, US$/oz Au-eq, cash cost)?
- ¿Los contratistas están valorizando de acuerdo con su avance y presupuesto?
- ¿Qué proyectos de mejora generan valor y cuáles no deben aprobarse?
- ¿Cómo comunicar todo esto al comité de costos en un solo tablero y un PPT?

Este proyecto construye el ecosistema completo de datos y analítica para responderlas:
**de la transacción sintética al reporte ejecutivo**, pasando por un cubo dimensional,
modelos de forecast, control presupuestal, valorización de contratistas y evaluación de inversiones.

---

## 2. Resultados principales (2026, corte octubre)

| Indicador | Valor | Comentario |
|---|---:|---|
| Real YTD ene–oct | **US$ 92.91 M** | vs. presupuesto YTD US$ 90.64 M |
| Desviación YTD | **+US$ 2.27 M (+2.5 %)** | 18 combinaciones área-categoría en ámbar, 0 en rojo |
| Cierre 2026 proyectado | **US$ 112.24 M** | vs. presupuesto 2026 US$ 109.87 M (**+2.16 %**) |
| Variación vs. 2025 | **+4.93 %** | mayor actividad y presión de materiales |
| Costo unitario | **US$ 148.72 / t** | US$ 1,023 / oz Au-eq |
| Cash cost | **US$ 750 / oz** | excluye depreciación y CAPEX |
| Productividad | **1.62 t/HH** | disponibilidad 88.3 %, utilización 78.5 % |
| Presupuesto 2027 formulado | **US$ 115.84 M** | OPEX 89.63 M / CAPEX 26.21 M |
| Proyectos aprobados (CAPEX ≤ 15 M) | **3 de 5** | CAPEX 6.37 M; VAN 4.18 M |

### Hallazgos ejecutivos

1. **Materiales y repuestos concentran el 59 % de la desviación YTD.** Materiales aporta
   +US$ 962 mil (+5.9 %) y repuestos +US$ 374 mil (+4.0 %). En materiales, el puente
   presupuestal muestra ~46 % volumen, ~21 % precio y ~32 % eficiencia/consumo.
2. **Todas las áreas están por encima de su presupuesto YTD.** Planta (+3.0 %),
   Proyectos (+2.8 %) y Mantenimiento (+2.5 %) lideran; no hay una sola área con ahorro neto.
3. **El forecast basado en drivers es 6.6 veces más preciso que el run-rate.**
   MAPE 2.16 % vs. 14.19 %; Holt-Winters 6.66 % y presupuesto remanente 4.99 %.
   El cierre 2026 se proyecta en US$ 112.24 M, US$ 2.37 M sobre el presupuesto.
4. **Los combustibles suben +2.7 % vs. presupuesto, pero no por precio.** Frente a 2025
   el efecto volumen explicó +US$ 140 mil y el precio restó US$ 32 mil: el consumo acompaña
   el mayor tonelaje tratado, no un choque de diésel.
5. **La valorización de contratistas cierra 6 % bajo presupuesto.** US$ 32.97 M vs.
   US$ 35.08 M en 2026; Desarrollo es la especialidad con mayor brecha (−8.7 %).
   Las penalidades son menores (US$ 91.5 mil YTD), pero las retenciones (10 %) y
   provisiones pendientes exigen seguimiento de caja y cierre.
6. **El proyecto de relleno en pasta destruye valor con los supuestos actuales.**
   VAN −US$ 3.19 M y TIR 1.1 %, muy por debajo del WACC de 12 %. En cambio, la
   renegociación de transporte (VAN 1.03 M, TIR 335 %) y el cambio de flota
   (VAN 2.44 M, TIR 27.7 %) son las mejores decisiones.
7. **El presupuesto 2027 crece 5.4 %.** Pasa de US$ 109.87 M vigentes 2026 a
   US$ 115.84 M formulados, con CAPEX creciendo más rápido (+8.3 %) que OPEX (+4.6 %).

> Detalle ampliado en [`docs/insights.md`](docs/insights.md).

---

## 3. Arquitectura

```mermaid
flowchart LR
    Y[config/parametros.yaml] --> F1[Fase 1<br/>Generación sintética]
    F1 --> RAW[(data/raw<br/>17 tablas Parquet)]
    RAW --> F2[Fase 2<br/>Modelo dimensional]
    F2 --> CUBO[(cubo_costos<br/>71,280 filas × 49 col)]
    F2 --> DUCK[(DuckDB<br/>um_andina.duckdb)]
    CUBO --> F3[Fase 3<br/>Presupuesto OPEX/CAPEX]
    CUBO --> F4[Fase 4<br/>Forecast + backtesting]
    CUBO --> F5[Fase 5<br/>Control de costos]
    RAW --> F6[Fase 6<br/>Contratistas]
    RAW --> F7[Fase 7<br/>Evaluación de proyectos]
    F3 --> BI[Fase 8<br/>Streamlit · 10 páginas]
    F4 --> BI
    F5 --> BI
    F6 --> BI
    F7 --> BI
    F3 --> R[Fase 9<br/>Excel + PowerPoint]
    F4 --> R
    F5 --> R
    F6 --> R
    R --> OUT[(data/exports)]
```

**Flujo:** `parametros.yaml` → datos crudos → cubo → análisis → dashboard/reportes.
Cada fase es un módulo independiente y se orquesta con `run_all.py`.

---

## 4. Stack tecnológico

| Capa | Herramientas |
|---|---|
| Datos | Python 3.11+, pandas, numpy, pyarrow, DuckDB |
| Modelamiento | statsmodels (Holt-Winters), scikit-learn (drivers), Monte Carlo |
| Visualización | Streamlit, Plotly |
| Reportes | XlsxWriter/openpyxl, python-pptx, kaleido |
| Calidad | pytest (43 tests), ruff, nbformat/nbconvert |

---

## 5. Estructura del repositorio

```
mining-cost-control/
├── config/
│   └── parametros.yaml          # semilla, producción, presupuesto, eventos, proyectos
├── src/
│   ├── utils.py                 # configuración, IO parquet, fechas, semillas
│   ├── generar_datos.py         # Fase 1: 456,838 filas sintéticas
│   ├── modelo_datos.py          # Fase 2: cubo, resúmenes y DuckDB
│   ├── presupuesto.py           # Fase 3: formulación, movimientos, Ppto vs Real
│   ├── forecast.py              # Fase 4: 4 métodos, backtesting, cierre y bandas
│   ├── control_costos.py        # Fase 5: waterfall, unitarios, drivers, productividad
│   ├── contratistas.py          # Fase 6: valorización, ranking, penalidades
│   ├── evaluacion_economica.py  # Fase 7: VAN/TIR/payback, tornado, Monte Carlo
│   └── reportes.py              # Fase 9: Excel 7 hojas + PPT 10 slides
├── app/
│   ├── Home.py                  # portada del dashboard
│   ├── comun.py                 # filtros globales, carga cacheada, formato
│   └── pages/                   # 10 páginas (Resumen → Suplementos)
├── notebooks/
│   └── 01_EDA_y_validacion.ipynb
├── tests/                       # 43 pruebas automatizadas
├── docs/
│   ├── diccionario_datos.md
│   ├── guia_usuario_SAP_BI.md
│   ├── insights.md
│   ├── linkedin.md
│   ├── preguntas_entrevista.md
│   └── capturas/
├── data/
│   ├── raw/                     # 17 tablas generadas
│   ├── processed/               # cubo y salidas analíticas
│   └── exports/                 # Excel y PowerPoint
├── .github/workflows/ci.yml     # lint + tests en cada push
├── run_all.py                   # pipeline end-to-end
├── pyproject.toml
├── requirements.txt             # dependencias del dashboard
├── requirements-dev.txt         # pipeline completo, tests y notebook
├── runtime.txt                  # Python 3.12 para Streamlit Cloud
└── LICENSE
```

---

## 6. Cómo ejecutar

### Requisitos

- Python 3.11 o superior
- Windows, Linux o macOS
- ~500 MB de disco para datos y salidas

### Instalación

```bash
git clone https://github.com/Fabian1808/mining-cost-control.git
cd mining-cost-control
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

# Dashboard solamente (lo que instala Streamlit Cloud)
pip install -r requirements.txt

# Pipeline completo, tests y notebook
pip install -r requirements-dev.txt
```

### Pipeline completo

```bash
python run_all.py --con-tests
```

Esto ejecuta, en orden: generación de datos → cubo/DuckDB → presupuesto 2027 →
reporte Ppto vs Real 2026-10 → forecast → control de costos → contratistas →
evaluación económica → Excel/PPT → tests.

Opciones:

```bash
python run_all.py                 # sin tests
python run_all.py --sin-reportes  # omite Excel/PPT
python run_all.py --anio 2026 --mes 10
```

### Ejecución fase por fase

```bash
python -m src.generar_datos
python -m src.modelo_datos
python -m src.presupuesto --anio 2027
python -m src.presupuesto --anio 2026 --mes 10 --reporte
python -m src.forecast
python -m src.control_costos --anio 2026 --mes 10
python -m src.contratistas
python -m src.evaluacion_economica
python -m src.reportes --mes 2026-10
```

### Dashboard

```bash
python -m streamlit run app/Home.py
```

Abrir `http://localhost:8501`. El sidebar permite filtrar por año, mes, área,
categoría y naturaleza; los filtros se comparten entre páginas.

### Publicar la demo online

La demo está publicada en Streamlit Community Cloud:
<https://mining-cost-control-cpvrkxwkx7hgxtdbi5eir2.streamlit.app/>. El repositorio
incluye los datos sintéticos en Parquet (~34 MB) para que funcione sin ejecutar el
pipeline. Para republicarla o clonar el despliegue:

1. Entra a [share.streamlit.io](https://share.streamlit.io) y autoriza tu cuenta de GitHub.
2. **New app** → repositorio `Fabian1808/mining-cost-control` → branch `main` → main file path **`app/Home.py`** → **Deploy**.
3. Copia la URL pública y actualiza los enlaces de este README y de `docs/linkedin.md`.

La guía detallada, con solución de problemas y checklist para LinkedIn, está en
[`docs/guia_despliegue.md`](docs/guia_despliegue.md).

### Notebook y tests

```bash
jupyter lab notebooks/01_EDA_y_validacion.ipynb
python -m pytest -q
ruff check .
```

---

## 7. Contenido del dashboard (10 páginas)

| # | Página | Contenido |
|---|---|---|
| 1 | Resumen ejecutivo | KPIs, evolución real vs. presupuesto, semáforo, desviaciones |
| 2 | Presupuesto OPEX/CAPEX | Formulación, mix por naturaleza, área y elemento |
| 3 | Real vs. Presupuesto | Tabla dinámica, heatmap, waterfall, filtros |
| 4 | Forecast | Serie real + proyección, bandas, comparación de métodos |
| 5 | Costos unitarios | US$/t, US$/oz, cash cost, por proceso y tendencia |
| 6 | Desviaciones y tendencias | Top desviaciones, anomalías, medias móviles, YoY |
| 7 | Productividad y drivers | t/HH, disponibilidad, utilización, correlaciones, elasticidad |
| 8 | Contratistas | Ranking, valorizado vs. presupuesto, penalidades, retenciones |
| 9 | Evaluación de proyectos | VAN/TIR/payback, tornado, Monte Carlo, priorización |
| 10 | Suplementos y transferencias | Sankey, timeline, presupuesto inicial → vigente |

Cada página permite descargar la tabla visible en Excel.

### Capturas

| Home | Resumen ejecutivo |
|---|---|
| ![Home](docs/capturas/00_home.jpeg) | ![Resumen ejecutivo](docs/capturas/01_resumen_ejecutivo.jpeg) |

| Forecast | Costos unitarios |
|---|---|
| ![Forecast](docs/capturas/04_forecast.jpeg) | ![Costos unitarios](docs/capturas/05_costos_unitarios.jpeg) |

| Contratistas | Evaluación de proyectos |
|---|---|
| ![Contratistas](docs/capturas/06_contratistas.jpeg) | ![Evaluación](docs/capturas/07_evaluacion_proyectos.jpeg) |

| Desviaciones y tendencias | Productividad y drivers |
|---|---|
| ![Desviaciones](docs/capturas/09_desviaciones_tendencias.jpeg) | ![Productividad](docs/capturas/10_productividad_drivers.jpeg) |

También están disponibles las capturas de Real vs Presupuesto, Presupuesto
OPEX/CAPEX y Suplementos/Transferencias en [`docs/capturas/`](docs/capturas/).

---

## 8. Modelo de datos

**17 tablas** en `data/raw` con **456,838 filas** en total:

- **7 dimensiones:** fecha (1,826), centro de costo (90), elemento de costo (150),
  WBS/proyecto (45), contratista (25), proveedor (300), material (400).
- **10 hechos:** real diario (289,211), presupuesto mensual (85,536), movimientos (3,000),
  forecast (39,300), producción mensual (60) y diaria (1,461), RRHH (8,400),
  equipos (22,962), valorización de contratistas (3,600) y proyectos (472).

El cubo `cubo_costos` tiene **71,280 filas × 49 columnas** (2023-01 a 2027-12) y se
exporta también a DuckDB para consultas SQL. Incluye medidas reales, presupuesto inicial
y vigente, forecast, desviaciones, ejecución, costo unitario, acumulados YTD/LTM,
semáforo y flag de mes cerrado.

Documentación completa de tablas y equivalencias SAP en
[`docs/diccionario_datos.md`](docs/diccionario_datos.md).

---

## 9. Metodología de forecast

Se comparan cuatro métodos con backtesting mensual por categoría:

| Método | MAPE promedio | RMSE promedio | Sesgo |
|---|---:|---:|---:|
| **Driver-based (regresión)** | **2.16 %** | US$ 22,849 | −0.5 % |
| Presupuesto restante ajustado | 4.99 % | US$ 66,141 | +1.3 % |
| Holt-Winters | 6.66 % | US$ 92,482 | +0.2 % |
| Run-rate 3 meses | 14.19 % | US$ 172,214 | −2.4 % |

El método ganador por categoría alimenta el cierre 2026 y las bandas de incertidumbre
(±1.28 RMSE acumulado). El detalle de backtesting, métricas y escenarios está en
`data/processed/forecast_*.parquet`.

---

## 10. Evaluación económica de proyectos

| Proyecto | CAPEX (US$) | VAN @12 % (US$) | TIR | Payback | Decisión |
|---|---:|---:|---:|---:|---|
| Renegociación contrato de transporte | 153,000 | **1,025,233** | 335.1 % | 1.3 a | ✅ Aprobado |
| Cambio de flota de acarreo | 4,284,000 | **2,435,482** | 27.7 % | 4.1 a | ✅ Aprobado |
| Optimización energética | 1,937,999 | **714,633** | 23.5 % | 4.3 a | ✅ Aprobado |
| Automatización perforación/voladura | 3,162,000 | −106,126 | 10.7 % | 5.3 a | ❌ Rechazado |
| Ampliación relleno en pasta | 8,024,000 | −3,190,908 | 1.1 % | 10.7 a | ❌ Rechazado |

Con una restricción de CAPEX de US$ 15 M se seleccionan los tres primeros
(CAPEX 6.37 M, VAN conjunto 4.18 M). La simulación Monte Carlo (5,000 escenarios
por proyecto) confirma alta probabilidad de VAN positivo en los tres aprobados
(100 %, 96.5 % y 90.7 %).

---

## 11. Reportes generados

- `data/exports/reporte_costos_2026_10.xlsx` — 7 hojas: Resumen, Real vs Ppto,
  Forecast, Costo Unitario, Desviaciones, Contratistas y Notas.
- `data/exports/comite_costos_2026_10.pptx` — 10 slides para comité de costos.

Ambos se regeneran con un solo comando y toman como fuente el cubo y las salidas
analíticas, por lo que siempre están alineados con el dashboard.

---

## 12. Calidad y tests

```text
43 passed
```

Cobertura funcional:

- Volumen y calibración del dataset (≥ 400,000 filas; OPEX/CAPEX 2024).
- Integridad del cubo, llave única, cuadre con el hecho y plausibilidad del cierre.
- Presupuesto 2027, movimientos y transferencias netas = 0.
- Forecast: 4 métodos, mejor método, bandas y coherencia del cierre.
- Control: waterfall contable, costos unitarios, drivers y productividad.
- Contratistas: neto = valorizado − penalidades − retención; ranking y KPIs.
- Proyectos: 5 proyectos, 25,000 escenarios Monte Carlo, restricción de CAPEX.
- Reportes: hojas Excel y slides PPT esperados.
- Utilidades y compilación de las 11 vistas de Streamlit.

---

## 13. Supuestos y limitaciones

- Datos 100 % ficticios; los montos y ratios son realistas para minería subterránea
  peruana, pero no representan a ninguna operación real.
- El presupuesto 2027 está “en formulación”; su ejecución es un plan, no un hecho.
- La valorización de contratistas para 2027 es programada (no ejecutada).
- El forecast asume continuidad de drivers y no incorpora quiebres exógenos
  (huelgas, desastres, cambios regulatorios).
- El cash cost es una aproximación gerencial, no un reporte bajo estándar IFRS.
- El dashboard es local; el despliegue público es opcional (Streamlit Cloud / HF Spaces).

## 14. Próximos pasos

1. Incorporar datos reales anonimizados vía conectores SAP (FI/CO, FM, PS) y validar
   el modelo con un período histórico real.
2. Añadir forecast jerárquico (área → categoría → elemento) con reconciliación.
3. Implementar alertas automáticas por correo/Teams cuando el semáforo pase a rojo.
4. Migrar el cubo a un warehouse (BigQuery/Snowflake) y el dashboard a Power BI.
5. Agregar escenarios de precio de metales y tipo de cambio al presupuesto 2028.

---

## 15. Documentación adicional

- [Guía de despliegue en GitHub + Streamlit Cloud](docs/guia_despliegue.md)
- [Diccionario de datos y equivalencias SAP](docs/diccionario_datos.md)
- [Guía de usuario SAP / BI](docs/guia_usuario_SAP_BI.md)
- [Insights de negocio para comité](docs/insights.md)
- [Texto para LinkedIn](docs/linkedin.md)
- [10 preguntas de entrevista con respuestas](docs/preguntas_entrevista.md)

---

## 16. Autor

**Analista de Costos y Presupuestos — Unidad Minera**
Proyecto de portafolio construido con Python, DuckDB, Streamlit y Plotly.

> Si te interesa el proyecto, puedes reutilizar la estructura citando la fuente.
> Recuerda mantener la naturaleza ficticia de los datos en cualquier publicación.
