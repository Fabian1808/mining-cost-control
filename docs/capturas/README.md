# Capturas del dashboard

Estas imágenes fueron tomadas de la aplicación Streamlit local
(`streamlit run app/Home.py`) con el tema claro del proyecto y los filtros
globales en **Año 2026** / **Mes de corte 10**.

| Archivo | Página | Uso sugerido |
|---|---|---|
| `00_home.jpeg` | Home / portada | Presentación general del proyecto |
| `01_resumen_ejecutivo.jpeg` | Resumen ejecutivo | Portada de LinkedIn / README |
| `02_real_vs_presupuesto.jpeg` | Real vs Presupuesto | Explicar desviaciones |
| `03_presupuesto.jpeg` | Presupuesto OPEX/CAPEX | Mostrar formulación y treemap |
| `04_forecast.jpeg` | Forecast | Mostrar cierre y precisión |
| `05_costos_unitarios.jpeg` | Costos unitarios | Mostrar US$/t y estructura fija/variable |
| `06_contratistas.jpeg` | Contratistas | Mostrar valorización y ranking |
| `07_evaluacion_proyectos.jpeg` | Evaluación de proyectos | Mostrar VAN/TIR y priorización |
| `08_suplementos_transferencias.jpeg` | Suplementos y transferencias | Mostrar Sankey y control presupuestal |
| `09_desviaciones_tendencias.jpeg` | Desviaciones y tendencias | Mostrar waterfall y heatmap |
| `10_productividad_drivers.jpeg` | Productividad y drivers | Mostrar t/HH, disponibilidad y correlaciones |

## Cómo regenerarlas

```bash
python -m streamlit run app/Home.py
```

1. Abrir cada página desde el sidebar.
2. Verificar que los filtros estén en **Año 2026** y **Mes de corte 10**.
3. Capturar la ventana a 1300 × 844 px (o similar, 16:10).
4. Guardar como JPEG/PNG con el nombre de la tabla.
5. Para un GIF: grabar 15–20 segundos navegando entre Resumen, Forecast y
   Evaluación de Proyectos.

> Las capturas incluyen datos sintéticos. No usar imágenes de operaciones reales.
