# 10 preguntas de entrevista — Analista de Costos y Presupuestos

> Respuestas modelo basadas en el proyecto UM-ANDINA. Adapta el lenguaje a tu
> experiencia y mantén la honestidad: el proyecto es un caso de portafolio con
> datos sintéticos, no una operación real.
>
> **Consejo:** usa la estructura **contexto → acción → resultado → aprendizaje**
> y cierra cada respuesta con una métrica.

---

## 1. ¿Cuál es la diferencia entre OPEX y CAPEX y cómo los controlas?

**Respuesta modelo:**

“OPEX es el gasto operativo del período: mano de obra, materiales, combustibles,
energía, servicios, repuestos. CAPEX es inversión capitalizable, normalmente asociada
a un proyecto o WBS: ampliación de planta, cambio de flota, desarrollo mina.

La diferencia no es solo contable; cambia el control. El OPEX se gestiona por centro
de costo y elemento, contra un presupuesto mensual. El CAPEX se gestiona por WBS y
proyecto, contra un presupuesto de inversión y un avance físico.

En el proyecto UM-ANDINA separé ambas naturalezas en el cubo. El presupuesto 2024 se
calibró en US$ 78 M OPEX y US$ 22 M CAPEX; para 2027 formulé US$ 89.63 M OPEX y
US$ 26.21 M CAPEX. En el dashboard, los filtros de naturaleza permiten verlos por
separado, y el reporte de desviaciones nunca mezcla ambos: comparar un CAPEX con un
presupuesto OPEX distorsiona el análisis.

Mi control diario sería: OPEX contra vigente mensual y YTD; CAPEX contra WBS, avance
físico y curva S. Un CAPEX subejecutado no siempre es bueno: puede significar retraso
de proyecto.”

---

## 2. ¿Cómo formulas un presupuesto anual?

**Respuesta modelo:**

“Lo hago en cinco pasos. Primero, la base histórica: costos reales por CC, elemento
y driver, depurados de eventos no recurrentes. Segundo, los supuestos del año:
producción, leyes, precios, tipo de cambio, inflación, dotación y tarifas. Tercero,
el motor: costo = cantidad × precio, con drivers físicos (t tratadas, m avanzados,
kg explosivo, kWh, horas hombre). Cuarto, la consolidación por área, naturaleza y
WBS, con validación OPEX + CAPEX = total. Quinto, la revisión con dueños de área y
el comité.

En UM-ANDINA construí la formulación 2027 desde una base 2024 calibrada, escalada
por un factor anual (1.141 para 2027), con eficiencias por categoría y estacionalidad
mensual. El resultado fue US$ 115.84 M, con OPEX 89.63 M y CAPEX 26.21 M.

Lo más importante es la trazabilidad: cada monto debe poder explicarse por volumen,
precio o eficiencia. Y la formulación debe incluir escenarios: si el tonelaje cae 8 %,
¿cómo se comporta el costo fijo? Ese análisis es el que evita presupuestos optimistas.”

---

## 3. ¿Qué es el presupuesto vigente y cómo gestionas suplementos y transferencias?

**Respuesta modelo:**

“El presupuesto vigente es el inicial más los suplementos, menos las reducciones,
más/menos las transferencias. Es el número contra el que realmente se controla, no el
inicial.

La diferencia clave: un suplemento aumenta el total del presupuesto; una transferencia
mueve saldo entre partidas o centros de costo y el neto debe ser cero. Una reducción
lo disminuye.

En el proyecto implementé el módulo con origen, destino, monto, justificación,
aprobador, estado y referencia. Las validaciones exigen: transferencias con origen y
destino, suplementos con destino, reducciones con origen, montos positivos y
transferencias netas = 0. En 2027, el presupuesto inicial formulado de US$ 115.84 M
pasó a US$ 117.11 M vigente (+1.1 %) por US$ 1.71 M de suplementos y US$ 0.45 M de
reducciones.

Mi regla de gestión es: ningún suplemento sin análisis de causa raíz y ninguna
transferencia sin validar el saldo del origen. Además, todo movimiento debe ser
trazable a un documento y a un aprobador según la matriz de delegación.”

---

## 4. ¿Cómo haces un forecast mensual y cómo mides su precisión?

**Respuesta modelo:**

“Uso un enfoque de varios métodos y selecciono por categoría con backtesting. Los
cuatro que comparé en UM-ANDINA fueron: run-rate de 3 meses, presupuesto restante
ajustado por desempeño YTD, Holt-Winters y regresión sobre drivers.

El backtesting consiste en simular cierres pasados: con datos hasta un mes de corte,
proyectar los meses siguientes y comparar contra el real. Mido MAPE, RMSE, sesgo y
WAPE. El mejor fue driver-based, con MAPE 2.16 %, versus 14.19 % del run-rate,
4.99 % del presupuesto restante y 6.66 % de Holt-Winters.

El forecast final combina meses cerrados (real) con meses futuros (proyección) y
genera bandas de incertidumbre. Para 2026, el cierre proyectado fue US$ 112.24 M,
con banda de 111.85–112.62 M, frente a un presupuesto de 109.87 M (+2.16 %).

Lo importante no es solo el número, sino la explicación: qué supuesto de volumen,
precio o eficiencia mueve el cierre. Un forecast sin drivers es un número difícil
de defender en comité.”

---

## 5. Te piden explicar una desviación de 5 % en materiales. ¿Cómo lo abordas?

**Respuesta modelo:**

“No empiezo por el total; empiezo por el puente. Separo la desviación en tres efectos:
volumen, precio y eficiencia/consumo. Luego bajo a las partidas que explican el 80 %
del gap (Pareto) y valido con el dueño del centro de costo.

En UM-ANDINA, materiales tenía +US$ 962 mil (+5.9 %). El waterfall mostró
+US$ 448 mil por volumen, +US$ 206 mil por precio y +US$ 309 mil por eficiencia.
Es decir, aproximadamente 46 % volumen, 21 % precio y 32 % consumo. Las partidas
principales eran equipos de planta CAPEX, obras civiles, instrumentación, shotcrete
y arena.

La conversación con Mina y Planta sería: ¿el mayor volumen justifica el consumo?, ¿el
precio está por encima de la tarifa negociada?, ¿hay mermas o retrabajos? Si el
volumen explica la mayor parte, el mensaje es que el presupuesto se quedó corto en
actividad; si es eficiencia, hay un plan de acción operativo.

Cierro con una acción concreta y medible: control de consumo por guardia, revisión de
metrados o renegociación, con impacto estimado y responsable.”

---

## 6. ¿Qué indicadores de costo unitario usas y por qué?

**Respuesta modelo:**

“Uso varios porque cada uno responde una pregunta distinta. US$/t tratada mide
eficiencia operativa y es el más usado en mina y planta. US$/oz Au-eq permite comparar
contra la industria y refleja el valor del metal. Cash cost US$/oz excluye depreciación
y CAPEX, y es el indicador de competitividad en efectivo. También uso US$/m avanzado
para desarrollo, US$/m³ de relleno y US$/m perforado para actividades específicas.

En UM-ANDINA, a octubre 2026 el costo unitario fue US$ 148.72/t, US$ 1,023/oz Au-eq
y cash cost US$ 750/oz. La productividad fue 1.62 t/HH, con disponibilidad de 88.3 %
y utilización de 78.5 %.

La lectura correcta es conjunta: el total puede subir y el unitario bajar si el
tonelaje crece más rápido. Por eso nunca reporto un solo indicador. Además, comparo
siempre contra presupuesto y contra el año anterior, y separo el efecto de mezcla
(qué áreas o procesos explican el cambio).”

---

## 7. ¿Cómo evalúas un proyecto de inversión?

**Respuesta modelo:**

“Construyo el flujo de caja incremental: CAPEX inicial, ahorros anuales, OPEX
diferencial, valor de rescate si aplica y vida útil. Descuento a la tasa de costo de
capital (12 % en el proyecto) y calculo VAN, TIR, payback e índice de rentabilidad.
Luego hago sensibilidad y Monte Carlo.

El VAN es la decisión principal: si es negativo, el proyecto destruye valor. La TIR
es útil para comparar, pero puede engañar con flujos no convencionales o proyectos de
muy corta vida. El payback mide liquidez, no rentabilidad. El índice de rentabilidad
ayuda a priorizar cuando hay restricción de capital.

En UM-ANDINA evalué cinco proyectos. La renegociación de transporte tuvo VAN
US$ 1.03 M y TIR 335 %; el cambio de flota, VAN US$ 2.44 M y TIR 27.7 %; la
optimización energética, VAN US$ 0.71 M. El relleno en pasta dio VAN −US$ 3.19 M y
la automatización −US$ 0.11 M. Con CAPEX disponible de US$ 15 M, seleccioné los tres
primeros (CAPEX 6.37 M, VAN 4.18 M).

La sensibilidad mostró qué variables mueven el VAN: precio del metal, ahorro real,
CAPEX y tasa. Eso permite presentar el proyecto con un rango, no con un solo número.”

---

## 8. ¿Cómo valorizas a un contratista y controlas retenciones y penalidades?

**Respuesta modelo:**

“La valorización es metrado ejecutado por precio unitario, más adicionales y
reajustes. Luego aplico penalidades por incumplimiento y retención (10 % habitual)
para obtener el monto neto a pagar. El control es contra tres referencias:
presupuestado, valorizado y ejecutado en SAP.

En UM-ANDINA modelé 25 contratistas y 7 especialidades. En 2026 el valorizado fue
US$ 32.97 M contra US$ 35.08 M presupuestados (−6.0 %). Todas las especialidades
estuvieron bajo presupuesto; Desarrollo tuvo la mayor brecha (−8.7 %). Las
penalidades fueron US$ 91.5 mil YTD y las retenciones representan aproximadamente
10 % del valorizado.

Mi control incluye: conciliación valorizado vs. SAP, avance físico vs. avance
valorizado, partidas observadas, retenciones acumuladas y provisiones pendientes.
No libero retenciones sin conformidad de avance y cierre contractual. Un valorizado
bajo no es automáticamente bueno: puede significar menor avance, y eso impacta el
plan de producción.”

---

## 9. ¿Cómo usarías SAP FI/CO, FM y PS junto con una herramienta BI?

**Respuesta modelo:**

“SAP es el sistema de registro; el BI es la capa de análisis. En FI/CO están los
costos reales por centro de costo, elemento y cuenta. En FM está el presupuesto, los
suplementos, transferencias y compromisos. En PS están los proyectos y WBS para CAPEX.

Mi flujo sería: cierre en SAP → extraer real, presupuesto vigente y compromisos →
cargar al cubo/BI → calcular desviaciones, forecast y costo unitario → publicar
dashboard y reporte para comité.

En el proyecto replico esa lógica: `id_cc` equivale a centro de costo CO,
`id_elemento` a elemento de costo, `id_wbs` a WBS de PS y los movimientos a
suplementos/transferencias de FM. El cubo consolida todo y el dashboard permite
navegar de área a elemento.

La clave es no duplicar la verdad: el BI no reemplaza a SAP, lo explica. Si hay
diferencias, se concilian contra el documento SAP y se documenta el ajuste. También
defino una capa de calidad: sin nulos críticos, montos positivos, llaves únicas y
cuadre con el mayor.”

---

## 10. ¿Cómo aseguras la calidad de los datos y la comunicación al comité?

**Respuesta modelo:**

“Calidad y comunicación son dos caras del mismo problema: si el dato no es confiable
o no se entiende, no se toma decisión.

En calidad aplico validaciones automáticas: volumen, nulos críticos, duplicados,
rangos físicos (le ley, recuperación, tonelaje), cuadre presupuesto vs. detalle,
transferencias netas = 0 y conciliación del cubo contra el hecho. En el proyecto tengo
43 tests automatizados y un pipeline que se detiene si una fase falla.

En comunicación uso una estructura fija: mensaje ejecutivo, evidencia ( waterfall,
top desviaciones, tendencia), implicancia y acción con responsable y plazo. No presento
más de 5–7 insights por comité. Cada número debe tener una explicación y una decisión
asociada.

También cuido la reproducibilidad: misma semilla, misma data, mismos resultados. Y
declaro los supuestos y limitaciones: datos sintéticos, forecast sin quiebres
exógenos, cash cost gerencial. Esa transparencia es lo que permite que el comité
confíe en el análisis y discuta la decisión, no la planilla.”

---

## Preguntas de cierre que puedes hacer al entrevistador

1. ¿Cuál es el principal dolor del área de costos hoy: dato, proceso o comunicación?
2. ¿Cómo se formula el presupuesto y qué tan involucradas están las áreas operativas?
3. ¿Qué herramientas usan (SAP, Power BI, Excel) y qué grado de automatización tienen?
4. ¿Cómo se mide el éxito del analista en los primeros 6 meses?
5. ¿Qué proyectos de mejora están en cartera y cómo se priorizan?

---

## Checklist antes de la entrevista

- [ ] Puedo explicar OPEX vs. CAPEX con un ejemplo minero.
- [ ] Sé calcular VAN, TIR y payback, y explicar sus limitaciones.
- [ ] Puedo describir un waterfall volumen/precio/eficiencia.
- [ ] Sé explicar la diferencia entre suplemento y transferencia.
- [ ] Tengo un caso concreto de una desviación y su plan de acción.
- [ ] Puedo hablar de SAP FI/CO, FM y PS sin exagerar mi experiencia.
- [ ] Llevo 2–3 capturas del dashboard y el enlace del repositorio.
- [ ] Aclaro que el proyecto es un caso de portafolio con datos sintéticos.
