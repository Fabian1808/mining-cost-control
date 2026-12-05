# Guía de usuario SAP / BI — UM-ANDINA

> **Dirigida a:** analistas de costos, jefes de área, planificación, contraloría y
> usuarios que consumen reportes de costo. No requiere conocimientos de programación.
>
> **Objetivo:** que cualquier usuario pueda leer el reporte mensual, navegar el
> dashboard, solicitar un suplemento o transferencia y entender la equivalencia con
> SAP FI/CO, FM y PS.
>
> Todos los datos son ficticios (UM-ANDINA, `seed=42`).

---

## 1. Conceptos mínimos

| Término | Definición |
|---|---|
| **OPEX** | Gasto operativo del período (mano de obra, materiales, servicios, energía). |
| **CAPEX** | Inversión capitalizable, asociada a un WBS/proyecto. |
| **Presupuesto inicial** | Monto aprobado al inicio del año. |
| **Presupuesto vigente** | Inicial + suplementos − reducciones ± transferencias. |
| **Suplemento** | Incremento del presupuesto aprobado; aumenta el total. |
| **Reducción** | Disminución del presupuesto; baja el total. |
| **Transferencia** | Movimiento entre partidas/CC; **no cambia el total**. |
| **Compromiso** | Gasto ya comprometido (orden de compra/contrato) aún no facturado. |
| **Forecast** | Proyección de cierre del año combinando real + meses futuros. |
| **Costo unitario** | Costo total dividido por una unidad física (t, oz, m). |
| **Cash cost** | Costo en efectivo por onza, excluye depreciación y CAPEX. |
| **Driver** | Variable física que explica el costo (t tratadas, kg explosivo, kWh). |
| **Valorización** | Liquidación mensual del avance de un contratista. |
| **Retención** | Porcentaje retenido al contratista hasta la liquidación final. |
| **Provisión** | Gasto estimado por facturas o servicios pendientes de recibir. |

---

## 2. Cómo leer el reporte mensual

El reporte de costos (Excel y dashboard) se organiza en cinco bloques:

### 2.1 Resumen ejecutivo

Responde: **¿cómo vamos?**

- Real YTD vs. presupuesto YTD.
- Desviación en US$ y %.
- Forecast de cierre y brecha vs. presupuesto anual.
- Semáforo: 🟢 verde ≤ 3 %, 🟡 ámbar ≤ 8 %, 🔴 rojo > 8 %.

**Lectura correcta:** una desviación positiva significa **sobrecosto** (gasto por
encima del presupuesto). En costos, “favorable” es negativo.

### 2.2 Real vs. Presupuesto

Responde: **¿dónde se origina la desviación?**

- Abrir por **área → categoría → elemento → centro de costo**.
- Comparar `monto_real` contra `monto_presupuesto_vigente` (no contra el inicial).
- Revisar `ejecucion_pct`: si a octubre es ~83 %, el gasto está en línea con 10/12.
- Usar el waterfall para separar **volumen, precio y eficiencia**.

### 2.3 Forecast

Responde: **¿cómo cerraremos?**

- Meses ene–oct: real.
- Meses nov–dic: forecast.
- `forecast_cierre` = real + proyección.
- Bandas: optimista (menor costo) y pesimista (mayor costo).
- Comparar el cierre proyectado contra el presupuesto anual y contra el año anterior.

### 2.4 Costos unitarios

Responde: **¿somos competitivos?**

- **US$/t tratada**: indicador principal de eficiencia operativa.
- **US$/oz Au-eq**: costo por onza equivalente.
- **Cash cost US$/oz**: competitividad frente a la industria.
- **US$/m avanzado**, **US$/m³ relleno**, **US$/m perforado**: eficiencia por actividad.

**Regla:** el costo unitario puede bajar aunque el costo total suba, si el tonelaje
crece más rápido. Siempre leer total y unitario juntos.

### 2.5 Desviaciones y tendencias

- **Top desviaciones:** las 10–20 partidas que explican la mayor parte del gap.
- **Anomalías:** movimientos atípicos por Z-score/IQR; requieren revisión, no
  necesariamente son errores.
- **Tendencias:** medias móviles 3/6/12 meses y variación YoY.
- **Estacionalidad:** marzo y septiembre tienen parada de planta; no comparar
  esos meses contra un mes normal sin ajustar.

---

## 3. Cómo usar el dashboard (BI)

### 3.1 Inicio

```bash
streamlit run app/Home.py
```

Abrir `http://localhost:8501`.

### 3.2 Filtros globales (sidebar)

| Filtro | Uso |
|---|---|
| **Año** | 2023–2027. Para control usar 2026. |
| **Mes de corte** | Por defecto el último mes con real (octubre 2026). |
| **Área** | Mina, Planta, Mantenimiento, etc. Vacío = todas. |
| **Categoría** | Materiales, Contratistas, Mano de obra, etc. |
| **Naturaleza** | OPEX / CAPEX. |
| **Centro de costo** | Filtro fino; útil para el dueño del CC. |

Los filtros se mantienen al cambiar de página. Si una página queda vacía,
revisar que la combinación de filtros tenga datos.

### 3.3 Páginas

| Página | Cuándo usarla |
|---|---|
| **1. Resumen ejecutivo** | Reunión mensual, comité, vista gerencial. |
| **2. Presupuesto OPEX/CAPEX** | Formulación 2027, mix y cobertura. |
| **3. Real vs. Presupuesto** | Explicar la desviación del mes. |
| **4. Forecast** | Cierre anual, escenarios, precisión. |
| **5. Costos unitarios** | Benchmarking y eficiencia. |
| **6. Desviaciones y tendencias** | Análisis profundo, anomalías. |
| **7. Productividad y drivers** | Relación costo-volumen, t/HH. |
| **8. Contratistas** | Valorización, ranking, penalidades. |
| **9. Evaluación de proyectos** | Decisiones de inversión. |
| **10. Suplementos y transferencias** | Trazabilidad presupuestal. |

### 3.4 Descargas

Cada tabla tiene botón **“Descargar Excel”**. Descarga exactamente la vista
filtrada, no la base completa. Para el reporte formal usar
`data/exports/reporte_costos_2026_10.xlsx`.

### 3.5 Buenas prácticas

1. Fijar año y mes de corte antes de interpretar.
2. No mezclar OPEX y CAPEX en un mismo análisis de eficiencia.
3. Comparar siempre contra presupuesto **vigente**.
4. Revisar si el mes tiene parada de planta o provisión de cierre.
5. Validar una anomalía con el dueño del centro de costo antes de ajustarla.

---

## 4. Flujo mensual de cierre (SAP → BI)

```text
1. Cierre contable en SAP (FI/CO)
        ↓
2. Costos reales imputados a CC/elemento/WBS
        ↓
3. Provisión de facturas pendientes
        ↓
4. Actualización del cubo (real + presupuesto vigente)
        ↓
5. Cálculo de desviaciones, forecast y semáforo
        ↓
6. Revisión con dueños de área
        ↓
7. Comité de costos (dashboard + PPT)
        ↓
8. Planes de acción y seguimiento
```

**Días típicos:** cierre contable D+3, revisión D+5, comité D+7.

---

## 5. Cómo solicitar un suplemento o transferencia

### 5.1 Suplemento (aumenta el presupuesto)

1. Identificar **CC destino**, **elemento destino** y monto.
2. Documentar la causa: mayor volumen, precio, alcance o emergencia.
3. Verificar que no exista saldo disponible en otra partida del mismo CC.
4. Registrar en SAP FM/CO con:
   - Tipo: `Suplemento`.
   - CC/elemento destino.
   - Monto y moneda.
   - Justificación y referencia.
   - Aprobador según matriz de delegación.
5. Estado inicial: **Pendiente**; pasa a **Aprobado** tras el visto bueno.
6. El presupuesto vigente se actualiza automáticamente en el cubo.

### 5.2 Transferencia (no cambia el total)

1. Identificar **CC/elemento origen** y **CC/elemento destino**.
2. Verificar que el origen tenga saldo disponible.
3. Registrar tipo `Transferencia` con ambos extremos.
4. La suma de transferencias debe ser **cero**; el sistema lo valida.
5. Aprobación y actualización del vigente.

### 5.3 Reducción

1. Identificar CC/elemento origen.
2. Documentar el ahorro o la menor necesidad.
3. Registrar tipo `Reducción`; baja el presupuesto vigente.

### 5.4 Reglas de control

- Ningún movimiento sin justificación y aprobador.
- Ningún suplemento sin análisis de causa raíz.
- Transferencias con origen = destino en monto (neto cero).
- Movimientos rechazados no afectan el vigente.
- Todo movimiento debe ser trazable a un documento de referencia.

---

## 6. Equivalencias SAP

### 6.1 FI/CO — Contabilidad y control de costos

| UM-ANDINA | SAP | Uso |
|---|---|---|
| `id_cc` | Centro de costo (`CSKS`) | Imputación y reporte por área. |
| `id_elemento` | Elemento de costo (`CSKA/CSKB`) | Clasificación del gasto. |
| `cuenta_contable` | Cuenta de mayor (`SKA1/SKB1`) | Contabilidad financiera. |
| `id_transaccion` | Documento (`BKPF/BSEG/ACDOCA`) | Trazabilidad del asiento. |
| `monto_usd` / `monto_pen` | Moneda local / documento | Conversión con tipo de cambio. |

**Transacción útil:** `KSB1` (costos por centro de costo), `CJI3` (reporte de
líneas de documento), `S_ALR_87013611` (costos por CC).

### 6.2 FM — Gestión presupuestaria

| UM-ANDINA | SAP | Uso |
|---|---|---|
| `monto_presupuesto_inicial` | Presupuesto inicial (`BPJA`) | Base aprobada. |
| `monto_presupuesto_vigente` | Disponible (`FMFCTR`) | Control de ejecución. |
| Suplemento | Suplemento de fondo | Incremento. |
| Transferencia | Transferencia entre partidas | Reasignación. |
| Compromiso | Compromiso/pedido (`FMBH`) | Gasto comprometido. |

**Transacciones útiles:** `FMBB` (presupuesto), `FMBH` (modificaciones),
`FMRP` (reporte presupuestal).

### 6.3 PS — Proyectos

| UM-ANDINA | SAP | Uso |
|---|---|---|
| `id_wbs` | Elemento PEP/WBS (`PRPS`) | Imputación CAPEX. |
| `nombre_proyecto` | Proyecto (`PROJ`) | Agrupación. |
| `fase` | Fase/estructura | Seguimiento. |
| `capex_usd` | Costo real/plan | Control de inversión. |

**Transacciones útiles:** `CJ20N` (estructura), `CJI3` (costos), `CJ30` (presupuesto).

### 6.4 Mapeo rápido de columnas

| Columna del proyecto | Equivalente SAP |
|---|---|
| `id_cc` | `CSKS-KOSTL` |
| `id_elemento` | `CSKA-KSTAR` |
| `cuenta_contable` | `SKA1-SAKNR` |
| `id_wbs` | `PRPS-PSPNR` |
| `id_proveedor` | `LFA1-LIFNR` |
| `id_material` | `MARA-MATNR` |
| `numero_documento` | `BKPF-BELNR` |
| `clase_documento` | `BKPF-BLART` |
| `periodo` | `BKPF-MONAT` / año fiscal |

---

## 7. Preguntas frecuentes

**¿Por qué el real no coincide con SAP?**
El cubo incluye provisiones de cierre y reclasificaciones; SAP puede estar en otra
fecha de corte. Validar `origen_dato` y `es_provision`.

**¿Por qué el presupuesto vigente es mayor que el inicial?**
Por suplementos aprobados. Revisar la página 10 (Suplementos y transferencias).

**¿Por qué una transferencia no cambia el total?**
Porque mueve saldo entre partidas; el neto debe ser cero.

**¿Qué significa un semáforo ámbar?**
Desviación entre 3 % y 8 %. Requiere explicación y plan de acción, no
necesariamente un suplemento.

**¿Por qué el costo unitario sube si el total baja?**
Porque el tonelaje bajó más que el costo (por ejemplo, parada de planta).

**¿Cómo se calcula el cash cost?**
Costo total menos depreciación y CAPEX, dividido por onzas Au-eq.

**¿Puedo descargar los datos?**
Sí, cada tabla del dashboard tiene botón Excel. Para análisis masivo usar
`data/processed/cubo_costos.parquet` o DuckDB.

**¿Los datos son reales?**
No. Son 100 % sintéticos y reproducibles con `seed=42`.

---

## 8. Matriz de responsabilidades

| Rol | Responsabilidad |
|---|---|
| **Analista de costos** | Cerrar el cubo, explicar desviaciones, preparar comité. |
| **Dueño de centro de costo** | Validar su real, explicar consumo y solicitar movimientos. |
| **Planificación** | Actualizar drivers, producción y forecast. |
| **Contraloría** | Revisar provisiones, retenciones y cumplimiento. |
| **Gerencia de operaciones** | Aprobar suplementos y planes de acción. |
| **Comité de costos** | Tomar decisiones y priorizar proyectos. |

---

## 9. Glosario rápido

- **YTD:** acumulado del año a la fecha.
- **LTM:** últimos doce meses.
- **WAPE:** error porcentual ponderado por volumen.
- **MAPE:** error porcentual absoluto medio.
- **RMSE:** raíz del error cuadrático medio.
- **VAN:** valor actual neto.
- **TIR:** tasa interna de retorno.
- **Payback:** tiempo de recuperación de la inversión.
- **Índice de rentabilidad:** VAN/ CAPEX; > 1 crea valor.
- **WACC:** costo promedio ponderado del capital (12 % en este proyecto).
- **Au-eq:** onzas equivalentes de oro, sumando todos los metales valorizados.
- **Factor de potencia:** kg de explosivo por tonelada.
- **Disponibilidad mecánica:** % del tiempo en que el equipo está apto.
- **Utilización:** % del tiempo disponible que se usa productivamente.

---

## 10. Soporte y reproducibilidad

- Pipeline: `python run_all.py --con-tests`
- Dashboard: `streamlit run app/Home.py`
- Reportes: `python -m src.reportes --mes 2026-10`
- Datos: `data/raw`, `data/processed`, `data/exports`
- Configuración: `config/parametros.yaml` (semilla, producción, presupuesto, eventos)

Ante cualquier diferencia, la fuente de verdad es el cubo
`data/processed/cubo_costos.parquet` y el archivo de parámetros.
