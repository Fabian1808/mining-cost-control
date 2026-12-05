# Diccionario de datos — UM-ANDINA

> **Naturaleza de los datos:** 100 % sintéticos y ficticios, generados con `seed=42`.
> **Fuente de verdad:** `config/parametros.yaml` + `src/generar_datos.py`.
> **Almacenamiento:** Parquet en `data/raw` y `data/processed`; DuckDB en
> `data/processed/um_andina.duckdb`.

---

## 1. Visión general

| Grupo | Tablas | Filas | Descripción |
|---|---|---:|---|
| Dimensiones | 7 | 2,836 | Fecha, centro de costo, elemento, WBS, contratista, proveedor, material |
| Hechos transaccionales | 4 | 417,047 | Real diario, presupuesto, movimientos, forecast |
| Hechos operativos | 4 | 32,883 | Producción mensual/diaria, RRHH, equipos |
| Hechos contractuales/financieros | 2 | 4,072 | Valorización de contratistas, proyectos de inversión |
| **Total** | **17** | **456,838** | |

Períodos cubiertos:

- Histórico real: **2023-01 a 2025-12**.
- Año en curso: **2026-01 a 2026-10** real; **2026-11 a 2026-12** forecast.
- Presupuesto: **2024 a 2027** (2027 en formulación).
- `dim_fecha`: **2023-01-01 a 2027-12-31** (1,826 días).

---

## 2. Dimensiones

### 2.1 `dim_fecha` — Calendario

| Columna | Tipo | Descripción |
|---|---|---|
| `fecha` | date | Fecha calendario |
| `anio`, `trimestre`, `mes`, `semana` | int | Componentes temporales |
| `nombre_mes`, `nombre_dia` | string | Etiquetas en español |
| `dia_semana` | int | 1 = lunes … 7 = domingo |
| `es_fin_de_mes` | bool | Último día del mes |
| `es_fin_de_semana` | bool | Sábado o domingo |
| `periodo_fiscal`, `periodo`, `anio_fiscal` | string/int | Clave mensual `YYYY-MM` y año fiscal |

**Uso:** tabla de fechas para series temporales, YTD, LTM y comparaciones YoY.

### 2.2 `dim_centro_costo` — Centros de costo (SAP CO)

| Columna | Tipo | Descripción |
|---|---|---|
| `id_cc` | string | Clave del centro de costo (ej. `CC-MIN-001`) |
| `nombre` | string | Nombre del centro de costo |
| `area` | string | Mina, Planta, Geología, Mantenimiento, Seguridad, Medio Ambiente, Logística, RRHH, G&A, Proyectos |
| `proceso` | string | Proceso operativo asociado |
| `responsable` | string | Responsable del centro de costo |
| `tipo` | string | Productivo / Auxiliar / Administrativo |
| `nivel` | string | Nivel o sector de mina (cuando aplica) |

**Equivalencia SAP:** centro de costo en **CO-OM** (`CSKS`), usado para imputación
de costos y reportes por área.

### 2.3 `dim_elemento_costo` — Elementos de costo (SAP CO)

| Columna | Tipo | Descripción |
|---|---|---|
| `id_elemento` | string | Clave del elemento (ej. `EL-MAT-001`) |
| `nombre` | string | Descripción del elemento |
| `categoria` | string | Mano de obra, Contratistas, Materiales, Combustibles, Energía, Repuestos, Servicios, Depreciación, Seguros, Otros |
| `subcategoria` | string | Detalle de la categoría |
| `tipo_costo` | string | Fijo / Variable |
| `naturaleza` | string | OPEX / CAPEX |
| `cuenta_contable` | string | Cuenta contable tipo SAP FI |
| `es_capex` | bool | Marca de capitalización |

**Equivalencia SAP:** elemento de costo en **CO-OM** (`CSKA/CSKB`) y cuenta de
mayor en **FI-GL** (`SKA1/SKB1`).

### 2.4 `dim_wbs_proyecto` — Proyectos y WBS (SAP PS)

| Columna | Tipo | Descripción |
|---|---|---|
| `id_wbs` | string | Elemento PEP/WBS (ej. `WBS-001`) |
| `nombre_proyecto` | string | Nombre del proyecto |
| `tipo` | string | Desarrollo mina, Exploración, Planta, Relaves, Sostenimiento, Seguridad, Sostenibilidad, TI |
| `fecha_inicio`, `fecha_fin` | date | Vigencia del proyecto |
| `estado` | string | Planificado / En ejecución / Cerrado |
| `centro_costo_responsable` | string | Centro de costo dueño |

**Equivalencia SAP:** **PS** (`PROJ`, `PRPS`); los costos CAPEX se imputan al WBS.

### 2.5 `dim_contratista` — Contratistas mineros

| Columna | Tipo | Descripción |
|---|---|---|
| `id_contratista` | string | Clave (ej. `CT-001`) |
| `razon_social` | string | Razón social ficticia |
| `especialidad` | string | Desarrollo, Sostenimiento, Perforación diamantina, Transporte, Servicios generales, Voladura, Relleno |
| `tipo_contrato` | string | Precio unitario (PU) / Suma alzada |
| `ruc`, `contacto`, `telefono` | string | Datos ficticios de contacto |
| `estado` | string | Activo / Inactivo |

### 2.6 `dim_proveedor` — Proveedores

| Columna | Tipo | Descripción |
|---|---|---|
| `id_proveedor` | string | Clave |
| `nombre` | string | Razón social ficticia |
| `rubro` | string | Giro del proveedor |
| `ruc`, `pais`, `estado` | string | Datos ficticios |
| `calificacion` | string | A / B / C |

### 2.7 `dim_material` — Materiales y repuestos

| Columna | Tipo | Descripción |
|---|---|---|
| `id_material` | string | Clave |
| `descripcion` | string | Descripción |
| `familia` | string | Explosivos, Aceros de perforación, Shotcrete, Pernos, Lubricantes, EPP, Repuestos, Reactivos de planta |
| `unidad` | string | Unidad de medida |
| `precio_base` | float | Precio unitario base US$ |
| `stock_min`, `lead_time_dias`, `criticidad` | num/string | Parámetros de inventario |

---

## 3. Hechos transaccionales

### 3.1 `fact_real_diario` — Costo real (SAP CO)

Grano: **una transacción de costo** (fecha, CC, elemento, WBS/proveedor/material).

| Columna | Tipo | Descripción |
|---|---|---|
| `id_transaccion` | string | Documento único |
| `fecha`, `anio`, `mes`, `periodo` | date/int/string | Fecha y período contable |
| `id_cc`, `nombre_cc` | string | Centro de costo |
| `id_elemento`, `nombre_elemento` | string | Elemento de costo |
| `categoria`, `tipo_costo`, `naturaleza` | string | Atributos del elemento |
| `id_wbs` | string | WBS del proyecto (nulo en OPEX) |
| `id_proveedor`, `id_contratista`, `id_material` | string | Referencias externas |
| `monto_usd` | float | Monto en dólares |
| `monto_pen` | float | Monto en soles |
| `tipo_cambio` | float | PEN/USD del mes |
| `cantidad`, `unidad`, `precio_unitario` | float/string | Cantidad y precio |
| `numero_documento`, `clase_documento`, `texto` | string | Referencia tipo SAP |
| `es_provision` | bool | Provisión de cierre (facturas tardías) |
| `origen_dato` | string | SAP / Manual / Provisión |

**Reglas:** sin nulos en fecha, CC, elemento, monto, categoría y naturaleza;
`monto_usd > 0`; eventos sembrados (diésel, sostenimiento N-750, provisiones,
outliers) quedan identificables.

### 3.2 `fact_presupuesto_mensual` — Presupuesto (SAP FM/CO)

Grano: **CC × elemento × año × mes × versión**.

| Columna | Tipo | Descripción |
|---|---|---|
| `id_cc`, `id_elemento` | string | Claves |
| `anio`, `mes`, `periodo` | int/string | Período |
| `peso` | float | Peso de distribución mensual |
| `area`, `nombre_elemento`, `categoria`, `tipo_costo`, `naturaleza`, `id_wbs` | string | Atributos |
| `monto_base_2024` | float | Monto base calibrado 2024 |
| `factor_anual` | float | Factor de escalamiento del año |
| `monto` | float | Monto del período |
| `version` | string | Aprobado / Revisado / Propuesta |
| `monto_presupuesto_inicial` | float | Presupuesto inicial (constante por año) |
| `monto_presupuesto` | float | Monto mensual presupuestado |
| `version_vigente` | bool | Versión vigente del año |

**Reglas:** OPEX + CAPEX 2024 = US$ 100 M (78 M OPEX / 22 M CAPEX);
2025 y 2026 tienen versión Aprobado y Revisado; 2027 es Propuesta.

### 3.3 `fact_movimientos_presupuesto` — Suplementos y transferencias

| Columna | Tipo | Descripción |
|---|---|---|
| `id_movimiento` | string | Folio |
| `fecha`, `periodo`, `anio`, `mes` | date/string/int | Fecha del movimiento |
| `tipo` | string | Suplemento / Transferencia / Reducción |
| `cc_origen`, `cc_destino` | string | Centros de costo origen/destino |
| `elemento_origen`, `elemento_destino` | string | Elementos origen/destino |
| `monto` | float | Monto US$ |
| `moneda` | string | USD |
| `justificacion` | string | Motivo del movimiento |
| `aprobador` | string | Aprobador |
| `estado` | string | Aprobado / Pendiente / Rechazado |
| `referencia` | string | Documento de referencia |

**Reglas:** transferencias con origen y destino; reducciones con origen;
suplementos con destino; transferencias netas = 0; montos positivos.

### 3.4 `fact_forecast_mensual` — Baseline de forecast (Fase 1)

Grano: **año × mes_cierre × método × mes_proyectado × CC × elemento**.

| Columna | Tipo | Descripción |
|---|---|---|
| `anio` | int | Año proyectado |
| `periodo_cierre`, `mes_cierre` | string/int | Corte de la versión |
| `mes_proyectado`, `periodo_proyectado` | int/string | Mes futuro proyectado |
| `id_cc`, `id_elemento`, `id_wbs` | string | Claves |
| `categoria`, `naturaleza` | string | Atributos |
| `monto_forecast` | float | Monto proyectado US$ |
| `metodo` | string | `run_rate_3m` / `presupuesto_restante` |

> Este hecho es una **muestra** de 150 combinaciones para backtesting.
> El forecast de producción se calcula en la Fase 4 a nivel de cubo.

---

## 4. Hechos operativos

### 4.1 `fact_produccion_mensual` — Producción

Grano: **mes**. 60 filas (2023-01 a 2027-12).

| Columna | Descripción |
|---|---|
| `periodo`, `anio`, `mes` | Período |
| `t_extraidas`, `t_tratadas`, `t_tratadas_plan` | Tonelaje extraído, tratado y plan |
| `ley_au_g_pt`, `ley_ag_g_pt`, `ley_pb_pct`, `ley_zn_pct`, `ley_cu_pct` | Leyes de cabeza |
| `rec_au`, `rec_ag`, `rec_pb`, `rec_zn`, `rec_cu` | Recuperaciones |
| `oz_au`, `oz_ag`, `t_pb`, `t_zn`, `t_cu` | Producción de finos |
| `au_eq_oz` | Onzas equivalentes de oro |
| `valor_metal_usd` | Valor bruto de metales |
| `precio_au`, `precio_ag`, `precio_pb`, `precio_zn`, `precio_cu` | Precios del mes |
| `metros_avance`, `m3_relleno`, `m_perforados` | Indicadores físicos |
| `factor_potencia_kg_t` | kg de explosivo por tonelada |
| `es_forecast` | Mes proyectado |

**Fórmulas clave:**

```
au_eq_oz = (oz_au × precio_au + oz_ag × precio_ag
            + t_pb × precio_pb + t_zn × precio_zn + t_cu × precio_cu) / precio_au
costo_unitario_usd_t = costo_total_usd / t_tratadas
cash_cost_usd_oz     = (costo_total − depreciación − CAPEX) / au_eq_oz
```

### 4.2 `fact_produccion_diaria`

Grano: **día**. Tonelaje diario, ley Au, disponibilidad y utilización de planta,
turno y centro de costo. Se usa para tendencias finas y estacionalidad.

### 4.3 `fact_rrhh_hh` — Horas hombre

Grano: **mes × área × CC × rol × tipo (propia/contratista)**. 8,400 filas.

| Columna | Descripción |
|---|---|
| `periodo`, `anio`, `mes`, `area`, `id_cc` | Período y ubicación |
| `rol`, `tipo` | Rol y tipo de dotación |
| `dotacion` | Personas equivalentes |
| `horas_hombre`, `horas_extra` | Horas trabajadas y extra |
| `costo_hora_usd`, `costo_total_usd` | Costo laboral |
| `ausentismo_pct`, `accidentes`, `horas_capacitacion` | Indicadores de gestión |

### 4.4 `fact_equipos` — Flota y disponibilidad

Grano: **equipo × día**. 22,962 filas.

| Columna | Descripción |
|---|---|
| `fecha`, `anio`, `mes`, `periodo`, `id_cc` | Período y CC |
| `id_equipo`, `tipo_equipo`, `modelo` | Identificación |
| `tipo_registro` | Operación / Parada / Mantenimiento |
| `horas_operativas`, `horas_parada`, `horas_mantenimiento` | Horas |
| `disponibilidad_mecanica`, `utilizacion` | Ratios 0–1 |
| `consumo_diesel_l`, `consumo_energia_kwh` | Consumos |
| `t_transportadas` | Tonelaje transportado |
| `estado` | Operativo / En mantenimiento |

---

## 5. Hechos contractuales y de inversión

### 5.1 `fact_valorizacion_contratista`

Grano: **período × contratista × partida**. 3,600 filas (2024-01 a 2027-12).

| Columna | Descripción |
|---|---|
| `periodo`, `anio`, `mes` | Período |
| `id_contratista`, `contratista`, `especialidad` | Contratista |
| `partida`, `unidad` | Partida contractual |
| `metrado_contractual`, `metrado` | Metrado contractual y ejecutado |
| `precio_unitario`, `monto_bruto` | Valorización bruta |
| `adicionales`, `avance_pct` | Adicionales y avance |
| `penalidades`, `retencion`, `monto_neto` | Deducciones y neto |
| `estado` | Valorizado / Observado / Aprobado |

**Fórmulas:**

```
monto_bruto  = metrado × precio_unitario + adicionales
retencion    = 10 % × monto_bruto (según config)
monto_neto   = monto_bruto − penalidades − retencion
```

La tabla procesada `contratistas_valorizacion.parquet` agrega presupuesto,
ejecutado SAP, provisión pendiente, avance y desviaciones.

### 5.2 `fact_proyectos_inversion`

Grano: **proyecto × mes**. 472 filas. Flujo de caja para VAN/TIR:

| Columna | Descripción |
|---|---|
| `id_proyecto`, `proyecto`, `tipo` | Identificación |
| `periodo`, `anio`, `mes`, `fase` | Período y fase |
| `capex_usd`, `ahorro_usd`, `opex_usd` | Componentes del flujo |
| `flujo_neto_usd`, `flujo_acumulado_usd` | Flujo del mes y acumulado |
| `vida_util_anios` | Vida útil |

---

## 6. Cubo `cubo_costos` (tabla analítica central)

Grano: **año × mes × CC × elemento × WBS**. 71,280 filas × 49 columnas.

### 6.1 Claves y atributos

`anio`, `mes`, `id_cc`, `id_elemento`, `id_wbs`, `periodo`, `fecha_periodo`,
`centro_costo`, `area`, `proceso`, `tipo_cc`, `responsable`, `elemento`,
`categoria`, `subcategoria`, `tipo_costo`, `naturaleza`, `cuenta_contable`,
`nombre_proyecto`, `tipo_wbs`.

### 6.2 Medidas de costo

| Columna | Descripción |
|---|---|
| `monto_real` | Costo real del mes |
| `cantidad_real` | Cantidad de transacciones o unidades |
| `n_transacciones` | Número de documentos |
| `monto_presupuesto_inicial` | Presupuesto original |
| `monto_presupuesto_vigente` | Inicial + suplementos − reducciones ± transferencias |
| `monto_forecast` | Forecast de meses futuros |
| `forecast_cierre` | Real en meses cerrados + forecast en meses futuros |
| `es_forecast` | Marca de mes proyectado |
| `es_mes_cerrado` | Mes con ejecución real |

### 6.3 Medidas de producción y precio

`t_tratadas`, `t_tratadas_plan`, `au_eq_oz`, `oz_au`, `oz_ag`, `metros_avance`,
`m3_relleno`, `m_perforados`, `ley_au_g_pt`, `precio_au`.

### 6.4 Medidas calculadas

| Columna | Fórmula / regla |
|---|---|
| `desviacion_abs` | `monto_real − monto_presupuesto_vigente` |
| `desviacion_pct` | `desviacion_abs / monto_presupuesto_vigente` |
| `ejecucion_pct` | `monto_real / monto_presupuesto_vigente` |
| `costo_unitario_usd_t` | `monto_real / t_tratadas` |
| `costo_unitario_forecast_usd_t` | `forecast_cierre / t_tratadas` |
| `acumulado_ytd` | Acumulado real desde enero del año |
| `acumulado_ppto_ytd` | Acumulado presupuestal desde enero |
| `acumulado_forecast_ytd` | Acumulado forecast desde enero |
| `acumulado_ltm` | Últimos 12 meses |
| `semaforo` | Verde ≤ 3 %, Ámbar ≤ 8 %, Rojo > 8 % de desvío |

**Semáforo:** se calcula sobre la desviación porcentual. En el reporte 2026-10
se observaron 58 combinaciones área-categoría en verde y 18 en ámbar.

### 6.5 Reglas de negocio del cubo

1. Los meses con `monto_real > 0` son meses cerrados.
2. Para meses cerrados, `forecast_cierre = monto_real`.
3. Para meses futuros del año en curso, `forecast_cierre = presupuesto_vigente × desempeño YTD`.
4. Para años sin ejecución (2027), `forecast_cierre = presupuesto_vigente` (plan).
5. `monto_presupuesto_vigente = inicial + suplementos − reducciones ± transferencias`.
6. Los acumulados YTD/LTM se calculan por combinación de CC-elemento-WBS.

---

## 7. Tablas derivadas (Fases 3 a 7)

| Archivo | Grano | Uso |
|---|---|---|
| `presupuesto_2027_formulado.parquet` | CC × elemento × mes | Formulación 2027 |
| `presupuesto_vigente_2027.parquet` | CC × elemento | Inicial, movimientos, vigente |
| `reporte_ppto_vs_real_2026_10.parquet` | área × categoría | Real vs Ppto con semáforo |
| `forecast_metricas.parquet` | categoría × método | MAPE, RMSE, sesgo, WAPE |
| `forecast_serie_2026.parquet` | mes | Real, forecast base, bandas |
| `forecast_cierre_2026.json` | anual | Cierre proyectado y brecha |
| `control_reporte_2026_10.parquet` | 5 niveles | Reporte multinivel |
| `control_waterfall_2026_10.parquet` | concepto × categoría | Puente presupuestal |
| `control_costos_unitarios.parquet` | nivel × nombre | US$/t, US$/oz, cash cost |
| `control_drivers.parquet` | driver | Correlación y elasticidad |
| `control_productividad_resumen.parquet` | anual | t/HH, disponibilidad, utilización |
| `control_anomalias.parquet` | fecha | Z-score / IQR |
| `control_tendencia.parquet` | mes | MM3, MM6, MM12, YoY |
| `contratistas_valorizacion.parquet` | período × contratista | Valorizado vs ppto vs SAP |
| `contratistas_ranking.parquet` | contratista | Ranking por costo y desvío |
| `contratistas_kpis.parquet` | período | KPIs contractuales |
| `evaluacion_proyectos.parquet` | proyecto | VAN, TIR, payback, PI |
| `evaluacion_sensibilidad.parquet` | proyecto × variable | Tornado |
| `evaluacion_montecarlo.parquet` | proyecto × escenario | 25,000 filas |
| `evaluacion_flujos.parquet` | proyecto × mes | Flujo de caja |

---

## 8. Equivalencias SAP

| Concepto del proyecto | SAP FI/CO | SAP FM | SAP PS |
|---|---|---|---|
| Centro de costo | `CSKS` (CO-OM) | Área funcional / partida | — |
| Elemento de costo | `CSKA/CSKB`, cuenta `SKA1/SKB1` | Partida presupuestaria | — |
| Documento de costo | `BKPF` / `BSEG` / `ACDOCA` | Compromiso / pedido | — |
| Presupuesto | — | `FMBH` / `FMFCTR` / `BPJA` | `PRPS` |
| Suplemento | — | Suplemento de fondo | Incremento de WBS |
| Transferencia | — | Transferencia entre partidas | Reasignación WBS |
| Proyecto CAPEX | Orden / cuenta de mayor | — | `PROJ` / `PRPS` |
| Proveedor | `LFA1` | — | — |
| Material | `MARA` | — | — |
| Contratista | `LFA1` + contrato | Compromiso | — |

**Mapeo práctico:**

- `id_cc` → centro de costo CO.
- `id_elemento` + `cuenta_contable` → elemento de costo / cuenta FI.
- `id_wbs` → elemento PEP/WBS de PS.
- `fact_movimientos_presupuesto` → documento de suplemento/transferencia FM.
- `monto_presupuesto_vigente` → presupuesto disponible FM (`disponible = vigente − ejecutado`).

---

## 9. Calidad de datos

Validaciones implementadas en `src/generar_datos.py` y `tests/`:

- Volumen total ≥ 400,000 filas (obtenido: 456,838).
- Sin nulos en columnas críticas del real.
- Montos positivos y claves únicas.
- Leyes y recuperaciones dentro de rangos físicos.
- Presupuesto 2024 calibrado a US$ 100 M (78 M OPEX / 22 M CAPEX).
- Transferencias netas = 0 y movimientos con origen/destino coherentes.
- Cubo sin duplicados en la llave y cuadrado contra `fact_real_diario`.
- Cierre 2026 dentro de una banda plausible (US$ 105–120 M).
- Waterfall contable: base + efectos = total.

---

## 10. Notas de uso

- Los montos están en **US$** salvo `monto_pen` (soles).
- Los ratios 0–1 (`disponibilidad`, `utilizacion`, `avance_pct`) se expresan
  como fracción; multiplicar por 100 para porcentaje.
- `forecast_cierre` es la medida correcta para reportes de cierre; `monto_forecast`
  solo contiene los meses proyectados.
- Para análisis de desviación usar `monto_presupuesto_vigente`, no el inicial.
- La valorización 2027 es **programada**, no ejecutada.
