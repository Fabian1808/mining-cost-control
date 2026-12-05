# -*- coding: utf-8 -*-
"""
generar_datos.py – FASE 1
=========================
Simulador de datos sintéticos de la Unidad Minera Ficticia Andina (UM-ANDINA).

Genera un modelo dimensional completo (dimensiones + hechos) con ≥ 400,000
filas, usando una semilla fija para que todo sea reproducible:

    python -m src.generar_datos

Salidas:
    data/raw/*.parquet          (tablas completas)
    data/raw/*_muestra.csv      (muestra legible de cada tabla)
    data/raw/resumen_generacion.json

Nota: todos los datos son 100 % ficticios. Cualquier parecido con una empresa
real es coincidencia. El objetivo es reproducir patrones realistas de una mina
subterránea polimetálica peruana para analizarlos con Python y BI.
"""
from __future__ import annotations

import argparse
import calendar
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

try:  # permite ejecutar tanto `python -m src.generar_datos` como el archivo directo
    from src.utils import (
        RUTA_RAW,
        asegurar_directorios,
        cargar_config,
        configurar_logging,
        guardar_muestra_csv,
        guardar_parquet,
        semilla_rng,
    )
except ImportError:  # pragma: no cover
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from src.utils import (  # type: ignore
        RUTA_RAW,
        asegurar_directorios,
        cargar_config,
        configurar_logging,
        guardar_muestra_csv,
        guardar_parquet,
        semilla_rng,
    )

LOG = configurar_logging()

# ---------------------------------------------------------------------------
# Catálogos base (nombres realistas de una mina subterránea peruana)
# ---------------------------------------------------------------------------
AREAS_CC = [
    ("Mina", "MIN", 1.40),
    ("Planta", "PLA", 1.30),
    ("Geología", "GEO", 0.55),
    ("Mantenimiento", "MANT", 1.05),
    ("Seguridad", "SEG", 0.35),
    ("Medio Ambiente", "MAM", 0.30),
    ("Logística", "LOG", 0.45),
    ("RRHH", "RRH", 0.30),
    ("G&A", "ADM", 0.40),
    ("Proyectos", "PRO", 0.85),
]

NOMBRES_CC: dict[str, list[str]] = {
    "Mina": [
        *[f"Mina – Desarrollo N-{nivel}" for nivel in range(500, 1000, 50)],
        *[f"Mina – Producción N-{nivel}" for nivel in range(500, 1000, 50)],
    ],
    "Planta": [
        "Planta – Chancado",
        "Planta – Molienda",
        "Planta – Flotación",
        "Planta – Espesamiento",
        "Planta – Filtrado",
        "Planta – Laboratorio metalúrgico",
        "Planta – Mantenimiento mecánico",
        "Planta – Mantenimiento eléctrico",
        "Planta – Instrumentación",
        "Planta – Relaves",
        "Planta – Reactivos",
        "Planta – Servicios industriales",
    ],
    "Geología": [
        "Geología – Exploración",
        "Geología – Modelamiento",
        "Geología – Muestreo",
        "Geología – Geomecánica",
        "Geología – Perforación diamantina",
        "Geología – Topografía",
        "Geología – Control de leyes",
        "Geología – Servicios técnicos",
    ],
    "Mantenimiento": [
        "Mantenimiento – Mina",
        "Mantenimiento – Planta",
        "Mantenimiento – Equipos móviles",
        "Mantenimiento – Eléctrico",
        "Mantenimiento – Instrumentación",
        "Mantenimiento – Taller",
        "Mantenimiento – Lubricación",
        "Mantenimiento – Neumáticos",
        "Mantenimiento – Soldadura",
        "Mantenimiento – Planificación",
        "Mantenimiento – Confiabilidad",
        "Mantenimiento – Infraestructura",
    ],
    "Seguridad": [
        "Seguridad – Operaciones",
        "Seguridad – Capacitación",
        "Seguridad – Vigilancia",
        "Seguridad – Salud ocupacional",
        "Seguridad – Higiene industrial",
        "Seguridad – Emergencias",
        "Seguridad – EPP",
        "Seguridad – Investigación de incidentes",
    ],
    "Medio Ambiente": [
        "Medio Ambiente – Monitoreo",
        "Medio Ambiente – Tratamiento de aguas",
        "Medio Ambiente – Residuos",
        "Medio Ambiente – Relaves",
        "Medio Ambiente – Emisiones",
        "Medio Ambiente – Cumplimiento",
    ],
    "Logística": [
        "Logística – Almacén",
        "Logística – Compras",
        "Logística – Transporte",
        "Logística – Fletes",
        "Logística – Aduanas",
        "Logística – Inventarios",
        "Logística – Distribución",
        "Logística – Contratistas",
    ],
    "RRHH": [
        "RRHH – Administración",
        "RRHH – Reclutamiento",
        "RRHH – Capacitación",
        "RRHH – Bienestar",
        "RRHH – Relaciones laborales",
    ],
    "G&A": [
        "G&A – Gerencia",
        "G&A – Finanzas",
        "G&A – Contabilidad",
        "G&A – TI",
        "G&A – Legal",
        "G&A – Comunicaciones",
        "G&A – Administración",
    ],
    "Proyectos": [
        "Proyectos – Desarrollo mina",
        "Proyectos – Planta",
        "Proyectos – Infraestructura",
        "Proyectos – Sostenibilidad",
    ],
}

# (nombre, tipo_costo, subcategoría) por categoría. La naturaleza se deduce del
# sufijo "CAPEX" para mantener el catálogo legible.
ELEMENTOS_BASE: dict[str, list[tuple[str, str, str]]] = {
    "Mano de obra": [
        ("Sueldo personal operativo mina", "Fijo", "Planilla"),
        ("Sueldo personal planta", "Fijo", "Planilla"),
        ("Sueldo personal mantenimiento", "Fijo", "Planilla"),
        ("Sueldo personal geología", "Fijo", "Planilla"),
        ("Sueldo supervisores", "Fijo", "Planilla"),
        ("Planilla administrativa", "Fijo", "Planilla"),
        ("Beneficios sociales", "Fijo", "Beneficios"),
        ("Gratificaciones", "Fijo", "Beneficios"),
        ("CTS", "Fijo", "Beneficios"),
        ("Seguro de salud", "Fijo", "Beneficios"),
        ("Horas extra", "Variable", "Horas extra"),
        ("Bonificación por turno", "Variable", "Beneficios"),
        ("Capacitación interna", "Fijo", "Capacitación"),
        ("Viáticos y movilidad", "Variable", "Viáticos"),
        ("Indemnizaciones", "Fijo", "Beneficios"),
        ("Alimentación personal", "Variable", "Alimentación"),
    ],
    "Contratistas": [
        ("Contratista desarrollo horizontal", "Variable", "Desarrollo"),
        ("Contratista desarrollo vertical", "Variable", "Desarrollo"),
        ("Contratista sostenimiento", "Variable", "Sostenimiento"),
        ("Contratista perforación diamantina", "Variable", "Perforación diamantina"),
        ("Contratista transporte mineral", "Variable", "Transporte"),
        ("Contratista relleno", "Variable", "Relleno"),
        ("Contratista voladura", "Variable", "Voladura"),
        ("Contratista servicios generales", "Variable", "Servicios generales"),
        ("Contratista limpieza industrial", "Variable", "Limpieza"),
        ("Contratista vigilancia", "Variable", "Vigilancia"),
        ("Contratista mantenimiento planta", "Variable", "Mantenimiento"),
        ("Desarrollo mina – CAPEX", "Variable", "Desarrollo"),
        ("Sostenimiento de capital – CAPEX", "Variable", "Sostenimiento"),
        ("Relleno en pasta – CAPEX", "Variable", "Relleno"),
        ("Relaves – CAPEX", "Variable", "Relaves"),
    ],
    "Materiales": [
        ("Explosivo emulsión", "Variable", "Explosivos"),
        ("Explosivo ANFO", "Variable", "Explosivos"),
        ("Accesorios de voladura", "Variable", "Explosivos"),
        ("Mecha lenta", "Variable", "Explosivos"),
        ("Detonadores electrónicos", "Variable", "Explosivos"),
        ("Pernos de anclaje", "Variable", "Pernos"),
        ("Malla electrosoldada", "Variable", "Shotcrete"),
        ("Shotcrete", "Variable", "Shotcrete"),
        ("Cemento", "Variable", "Shotcrete"),
        ("Arena", "Variable", "Shotcrete"),
        ("Fibra de acero", "Variable", "Shotcrete"),
        ("Aceros de perforación", "Variable", "Aceros de perforación"),
        ("Barras de perforación", "Variable", "Aceros de perforación"),
        ("Brocas", "Variable", "Aceros de perforación"),
        ("EPP", "Variable", "EPP"),
        ("Reactivos de flotación", "Variable", "Reactivos de planta"),
        ("Cal", "Variable", "Reactivos de planta"),
        ("Floculante", "Variable", "Reactivos de planta"),
        ("Tuberías y fittings", "Variable", "Tuberías"),
        ("Obras civiles – CAPEX", "Variable", "Obras civiles"),
        ("Equipos de planta – CAPEX", "Variable", "Equipos"),
        ("Instrumentación – CAPEX", "Variable", "Instrumentación"),
    ],
    "Combustibles": [
        ("Diésel equipos mina", "Variable", "Diésel"),
        ("Diésel planta", "Variable", "Diésel"),
        ("Diésel generación", "Variable", "Diésel"),
        ("Gasolina", "Variable", "Gasolina"),
        ("GLP", "Variable", "GLP"),
        ("Aceites hidráulicos", "Variable", "Lubricantes"),
        ("Grasas", "Variable", "Lubricantes"),
        ("Lubricantes", "Variable", "Lubricantes"),
        ("AdBlue", "Variable", "AdBlue"),
        ("Kerosene", "Variable", "Kerosene"),
    ],
    "Energía": [
        ("Energía eléctrica mina", "Variable", "Electricidad"),
        ("Energía eléctrica planta", "Variable", "Electricidad"),
        ("Energía eléctrica oficinas", "Variable", "Electricidad"),
        ("Potencia contratada", "Fijo", "Electricidad"),
        ("Peaje de transmisión", "Fijo", "Electricidad"),
        ("Energía ventilación", "Variable", "Electricidad"),
        ("Energía bombeo", "Variable", "Electricidad"),
        ("Energía taller", "Variable", "Electricidad"),
    ],
    "Repuestos": [
        ("Repuestos scoop", "Variable", "Equipos móviles"),
        ("Repuestos jumbo", "Variable", "Equipos móviles"),
        ("Repuestos camión minero", "Variable", "Equipos móviles"),
        ("Repuestos locomotora", "Variable", "Equipos móviles"),
        ("Repuestos bomba", "Variable", "Equipos planta"),
        ("Repuestos compresora", "Variable", "Equipos planta"),
        ("Repuestos chancadora", "Variable", "Equipos planta"),
        ("Repuestos molino", "Variable", "Equipos planta"),
        ("Repuestos celda flotación", "Variable", "Equipos planta"),
        ("Repuestos filtro prensa", "Variable", "Equipos planta"),
        ("Neumáticos", "Variable", "Equipos móviles"),
        ("Sellos y O-rings", "Variable", "Equipos planta"),
        ("Componentes hidráulicos", "Variable", "Equipos móviles"),
        ("Componentes eléctricos", "Variable", "Equipos planta"),
        ("Repuestos espesador", "Variable", "Equipos planta"),
        ("Equipos de acarreo – CAPEX", "Variable", "Equipos móviles"),
    ],
    "Servicios": [
        ("Mantenimiento preventivo", "Variable", "Mantenimiento"),
        ("Mantenimiento correctivo", "Variable", "Mantenimiento"),
        ("Servicio de laboratorio", "Variable", "Laboratorio"),
        ("Servicio de topografía", "Variable", "Topografía"),
        ("Transporte de personal", "Fijo", "Transporte"),
        ("Servicio de vigilancia", "Fijo", "Vigilancia"),
        ("Servicio de limpieza", "Fijo", "Limpieza"),
        ("Servicio de alimentación", "Fijo", "Alimentación"),
        ("Servicio de agua", "Variable", "Servicios básicos"),
        ("Servicio de internet", "Fijo", "Servicios básicos"),
        ("Servicio de telefonía", "Fijo", "Servicios básicos"),
        ("Auditoría externa", "Fijo", "Consultoría"),
        ("Servicio legal", "Fijo", "Consultoría"),
        ("Consultoría técnica", "Variable", "Consultoría"),
        ("Salud ocupacional", "Fijo", "Salud"),
        ("Servicio de capacitación", "Fijo", "Capacitación"),
        ("Gestión ambiental", "Variable", "Ambiental"),
        ("Monitoreo ambiental", "Variable", "Ambiental"),
        ("Tratamiento de efluentes", "Variable", "Ambiental"),
        ("Disposición de residuos", "Variable", "Ambiental"),
        ("Ventilación – CAPEX", "Variable", "Ventilación"),
        ("Exploración de capital – CAPEX", "Variable", "Exploración"),
    ],
    "Depreciación": [
        ("Depreciación scoop", "Fijo", "Equipos móviles"),
        ("Depreciación jumbo", "Fijo", "Equipos móviles"),
        ("Depreciación camión minero", "Fijo", "Equipos móviles"),
        ("Depreciación planta", "Fijo", "Planta"),
        ("Depreciación infraestructura", "Fijo", "Infraestructura"),
        ("Depreciación equipos auxiliares", "Fijo", "Equipos"),
        ("Depreciación oficinas", "Fijo", "Infraestructura"),
        ("Depreciación software", "Fijo", "TI"),
    ],
    "Seguros": [
        ("Seguro de equipos", "Fijo", "Equipos"),
        ("Seguro de responsabilidad civil", "Fijo", "Responsabilidad"),
        ("Seguro de accidentes", "Fijo", "Personal"),
        ("Seguro de vida", "Fijo", "Personal"),
        ("Seguro vehicular", "Fijo", "Vehículos"),
        ("Seguro de instalaciones", "Fijo", "Instalaciones"),
        ("Seguro ambiental", "Fijo", "Ambiental"),
        ("Seguro de transporte", "Fijo", "Transporte"),
    ],
    "Otros": [
        ("Viáticos", "Variable", "Viajes"),
        ("Pasajes", "Variable", "Viajes"),
        ("Gastos de representación", "Fijo", "Administrativo"),
        ("Útiles de oficina", "Fijo", "Administrativo"),
        ("Material de escritorio", "Fijo", "Administrativo"),
        ("Comunicaciones", "Fijo", "Administrativo"),
        ("Licencias de software", "Fijo", "TI"),
        ("Capacitación externa", "Fijo", "Capacitación"),
        ("Gastos bancarios", "Fijo", "Financiero"),
        ("Impuestos municipales", "Fijo", "Tributario"),
        ("Regalías", "Variable", "Tributario"),
        ("Fletes", "Variable", "Logística"),
        ("Aduanas", "Variable", "Logística"),
        ("Consultoría externa", "Variable", "Consultoría"),
        ("Estudios ambientales", "Variable", "Ambiental"),
        ("Permisos y licencias", "Fijo", "Legal"),
        ("Donaciones", "Fijo", "Social"),
        ("Gastos de viaje", "Variable", "Viajes"),
        ("Suscripciones", "Fijo", "Administrativo"),
        ("Publicidad", "Fijo", "Comercial"),
        ("Gastos de asamblea", "Fijo", "Administrativo"),
        ("Multas e infracciones", "Variable", "Legal"),
        ("Servicios de terceros", "Variable", "Servicios"),
        ("Gastos varios", "Variable", "Administrativo"),
        ("Provisiones y ajustes", "Variable", "Contable"),
    ],
}

# Categorías de costo que pueden aparecer en cada área (para combinaciones CC-elemento)
CATEGORIAS_POR_AREA: dict[str, list[str]] = {
    "Mina": list(ELEMENTOS_BASE.keys()),
    "Planta": list(ELEMENTOS_BASE.keys()),
    "Geología": ["Mano de obra", "Contratistas", "Materiales", "Servicios", "Depreciación", "Seguros", "Otros"],
    "Mantenimiento": ["Mano de obra", "Contratistas", "Materiales", "Combustibles", "Energía", "Repuestos", "Servicios", "Depreciación", "Seguros", "Otros"],
    "Seguridad": ["Mano de obra", "Contratistas", "Materiales", "Servicios", "Depreciación", "Seguros", "Otros"],
    "Medio Ambiente": ["Mano de obra", "Contratistas", "Materiales", "Servicios", "Depreciación", "Seguros", "Otros"],
    "Logística": ["Mano de obra", "Contratistas", "Combustibles", "Repuestos", "Servicios", "Depreciación", "Seguros", "Otros"],
    "RRHH": ["Mano de obra", "Servicios", "Depreciación", "Seguros", "Otros"],
    "G&A": ["Mano de obra", "Servicios", "Depreciación", "Seguros", "Otros"],
    "Proyectos": ["Mano de obra", "Contratistas", "Materiales", "Repuestos", "Servicios", "Depreciación", "Otros"],
}

PESO_CATEGORIA = {
    "Mano de obra": 1.10,
    "Contratistas": 1.50,
    "Materiales": 1.05,
    "Combustibles": 0.95,
    "Energía": 0.90,
    "Repuestos": 1.00,
    "Servicios": 0.80,
    "Depreciación": 0.85,
    "Seguros": 0.35,
    "Otros": 0.45,
}

CATEGORIAS_MATERIAL = {"Materiales", "Combustibles", "Repuestos"}
CATEGORIAS_CONTRATISTA = {"Contratistas"}
CATEGORIAS_SIN_PROVEEDOR = {"Mano de obra", "Depreciación", "Seguros"}

FAMILIAS_MATERIAL = {
    "Explosivos": ("kg", (2.5, 8.0)),
    "Aceros de perforación": ("un", (80.0, 450.0)),
    "Pernos": ("un", (12.0, 60.0)),
    "Shotcrete": ("kg", (0.25, 1.20)),
    "EPP": ("un", (15.0, 180.0)),
    "Reactivos de planta": ("kg", (1.2, 9.0)),
    "Lubricantes": ("l", (3.0, 18.0)),
    "Combustibles": ("l", (1.0, 2.2)),
    "Repuestos": ("un", (120.0, 4200.0)),
    "Tuberías": ("m", (8.0, 95.0)),
    "Equipos": ("un", (3500.0, 85000.0)),
    "Instrumentación": ("un", (450.0, 12000.0)),
    "Obras civiles": ("m2", (35.0, 220.0)),
}

UNIDAD_POR_CATEGORIA = {
    "Mano de obra": "h",
    "Contratistas": "servicio",
    "Materiales": "kg",
    "Combustibles": "l",
    "Energía": "kWh",
    "Repuestos": "un",
    "Servicios": "servicio",
    "Depreciación": "mes",
    "Seguros": "mes",
    "Otros": "servicio",
}

ESPECIALIDADES = [
    "Desarrollo",
    "Sostenimiento",
    "Perforación diamantina",
    "Transporte",
    "Servicios generales",
    "Voladura",
    "Relleno",
]

PARTIDAS_CONTRATISTA = {
    "Desarrollo": [("Avance horizontal", "m"), ("Avance vertical", "m"), ("Preparación de mina", "m")],
    "Sostenimiento": [("Shotcrete", "m3"), ("Pernos de anclaje", "un"), ("Malla electrosoldada", "m2")],
    "Perforación diamantina": [("Perforación diamantina", "m"), ("Testigos", "m"), ("Movilización", "servicio")],
    "Transporte": [("Transporte mineral", "t"), ("Transporte personal", "persona"), ("Acarreo", "t")],
    "Servicios generales": [("Limpieza", "mes"), ("Mantenimiento", "mes"), ("Servicios auxiliares", "mes")],
    "Voladura": [("Voladura producción", "t"), ("Voladura desarrollo", "m"), ("Carguío", "t")],
    "Relleno": [("Relleno cementado", "m3"), ("Relleno detrítico", "m3"), ("Preparación de relleno", "m3")],
}

NOMBRES_PROVEEDOR = [
    "Andes", "Pacífico", "Central", "Sur Andino", "Cordillera", "Altiplano", "Titicaca",
    "Inca", "Wiracocha", "Pachamama", "Inti", "Kori", "Qori", "Illimani", "Aconcagua",
    "Misti", "Chachani", "Pichu", "Sacsay", "Ollanta", "Manco", "Atahualpa", "Túpac",
    "Chincha", "Nazca", "Paracas", "Moche", "Chavín", "Caral", "Sechín",
]
SUFIJOS_PROVEEDOR = [
    "Servicios Industriales", "Suministros Mineros", "Ingeniería", "Logística",
    "Comercial", "Import & Export", "Tecnología", "Consultores", "Equipos", "Soluciones",
]

RESPONSABLES = [
    "Ing. Carlos Quispe", "Ing. María Huamán", "Ing. Jorge Mamani", "Ing. Rocío Condori",
    "Ing. Luis Ccopa", "Ing. Ana Torres", "Ing. Pedro Apaza", "Ing. Elena Chávez",
    "Ing. Raúl Paredes", "Ing. Sofía Flores", "Ing. Miguel Ticona", "Ing. Lucía Rojas",
    "Ing. Víctor Cáceres", "Ing. Paola Vargas", "Ing. Hugo Salazar", "Ing. Diana Loayza",
    "Ing. Édgar Montes", "Ing. Rosa Mendoza", "Ing. Percy Yáñez", "Ing. Gabriela Sosa",
]

APROBADORES = [
    "Gerente de Operaciones", "Gerente de Finanzas", "Superintendente de Mina",
    "Superintendente de Planta", "Jefe de Costos", "Gerente General",
    "Comité de Inversiones", "Gerente de Proyectos",
]


def _dias_del_mes(anio: int, mes: int) -> int:
    return calendar.monthrange(int(anio), int(mes))[1]


def _periodos(anio_inicio: int, anio_fin: int, mes_inicio: int = 1, mes_fin: int = 12) -> list[str]:
    out: list[str] = []
    for anio in range(anio_inicio, anio_fin + 1):
        m0 = mes_inicio if anio == anio_inicio else 1
        m1 = mes_fin if anio == anio_fin else 12
        for mes in range(m0, m1 + 1):
            out.append(f"{anio:04d}-{mes:02d}")
    return out


def _etiqueta_mes(mes: int) -> str:
    return ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"][mes - 1]


# ---------------------------------------------------------------------------
# DIMENSIONES
# ---------------------------------------------------------------------------
def crear_dim_fecha(cfg: dict[str, Any]) -> pd.DataFrame:
    inicio = f"{cfg['periodos']['anio_inicio_historico']}-01-01"
    fin = cfg["periodos"]["fin_dim_fecha"]
    fechas = pd.date_range(inicio, fin, freq="D")
    df = pd.DataFrame({"fecha": fechas})
    df["anio"] = df["fecha"].dt.year
    df["trimestre"] = df["fecha"].dt.quarter
    df["mes"] = df["fecha"].dt.month
    df["nombre_mes"] = df["mes"].map(_etiqueta_mes)
    df["semana"] = df["fecha"].dt.isocalendar().week.astype(int)
    df["dia_semana"] = df["fecha"].dt.dayofweek + 1
    df["nombre_dia"] = df["fecha"].dt.day_name(locale=None)
    df["es_fin_de_mes"] = df["fecha"].dt.is_month_end
    df["es_fin_de_semana"] = df["fecha"].dt.dayofweek >= 5
    df["periodo_fiscal"] = df["fecha"].dt.strftime("%Y-%m")
    df["periodo"] = df["periodo_fiscal"]
    df["anio_fiscal"] = df["anio"]
    return df


def crear_dim_centro_costo() -> pd.DataFrame:
    filas: list[dict[str, Any]] = []
    secuencial = 1
    for area, prefijo, _peso in AREAS_CC:
        for nombre in NOMBRES_CC[area]:
            proceso = nombre.split("–")[-1].strip() if "–" in nombre else area
            tipo = "productivo" if area in {"Mina", "Planta"} else (
                "administrativo" if area in {"G&A", "RRHH"} else "auxiliar"
            )
            filas.append(
                {
                    "id_cc": f"CC-{prefijo}-{secuencial:03d}",
                    "nombre": nombre,
                    "area": area,
                    "proceso": proceso,
                    "responsable": RESPONSABLES[(secuencial - 1) % len(RESPONSABLES)],
                    "tipo": tipo,
                    "nivel": next((f"N-{n}" for n in range(500, 1000, 50) if f"N-{n}" in nombre), None),
                }
            )
            secuencial += 1
    df = pd.DataFrame(filas)
    assert len(df) == 90, f"Se esperaban 90 centros de costo y se generaron {len(df)}"
    return df


def crear_dim_elemento_costo() -> pd.DataFrame:
    filas: list[dict[str, Any]] = []
    base_cuenta = {
        "Mano de obra": 621100,
        "Contratistas": 622100,
        "Materiales": 611100,
        "Combustibles": 612100,
        "Energía": 613100,
        "Repuestos": 614100,
        "Servicios": 623100,
        "Depreciación": 681100,
        "Seguros": 651100,
        "Otros": 659100,
    }
    for categoria, elementos in ELEMENTOS_BASE.items():
        for i, (nombre, tipo_costo, subcategoria) in enumerate(elementos, start=1):
            naturaleza = "CAPEX" if "CAPEX" in nombre else "OPEX"
            filas.append(
                {
                    "id_elemento": f"EL-{categoria[:3].upper()}-{i:03d}",
                    "nombre": nombre,
                    "categoria": categoria,
                    "subcategoria": subcategoria,
                    "tipo_costo": tipo_costo,
                    "naturaleza": naturaleza,
                    "cuenta_contable": str(base_cuenta[categoria] + i),
                    "es_capex": naturaleza == "CAPEX",
                }
            )
    df = pd.DataFrame(filas)
    assert len(df) == 150, f"Se esperaban 150 elementos de costo y se generaron {len(df)}"
    return df


def crear_dim_wbs(cfg: dict[str, Any]) -> pd.DataFrame:
    proyectos = [
        ("Ampliación de planta de relleno en pasta", "Relaves"),
        ("Profundización Nivel 1000", "Desarrollo mina"),
        ("Exploración brownfield sector norte", "Exploración"),
        ("Ampliación capacidad planta 2,500 t/d", "Planta"),
        ("Nueva subestación eléctrica 22.9 kV", "Planta"),
        ("Sostenimiento de capital N-750", "Sostenimiento"),
        ("Repotenciación de ventilación principal", "Sostenibilidad"),
        ("Depósito de relaves – etapa 3", "Relaves"),
        ("Implementación de sistema dispatch", "TI"),
        ("Mejora de campamento minero", "Sostenibilidad"),
    ]
    tipos_codigo = {
        "Desarrollo mina": "DES",
        "Exploración": "EXP",
        "Planta": "PLA",
        "Relaves": "REL",
        "Sostenimiento": "SOS",
        "Seguridad": "SEG",
        "Sostenibilidad": "TRA",
        "TI": "TIC",
    }
    codigos = list(tipos_codigo.values())
    filas: list[dict[str, Any]] = []
    # Los 5 primeros son proyectos conocidos; el resto se genera para completar 45 WBS
    for i in range(45):
        if i < len(proyectos):
            nombre, tipo = proyectos[i]
            anio = 2026 if i < 2 else 2027
        else:
            tipo = ["Desarrollo mina", "Exploración", "Planta", "Relaves", "Sostenimiento", "Seguridad", "Sostenibilidad", "TI"][i % 8]
            letra = {"Desarrollo mina": "Desarrollo", "Exploración": "Exploración", "Planta": "Planta", "Relaves": "Relaves", "Sostenimiento": "Sostenimiento", "Seguridad": "Seguridad", "Sostenibilidad": "Sostenibilidad", "TI": "TI"}[tipo]
            nombre = f"{letra} – Proyecto {i - len(proyectos) + 1:02d}"
            anio = 2026 + (i % 3)
        codigo = tipos_codigo.get(tipo, codigos[i % len(codigos)])
        estado = "Ejecución" if i < 8 else ("En formulación" if i < 20 else "Aprobado")
        filas.append(
            {
                "id_wbs": f"UM{str(anio)[-2:]}-{codigo}-{i + 1:03d}",
                "nombre_proyecto": nombre,
                "tipo": tipo,
                "fecha_inicio": f"{anio}-01-01",
                "fecha_fin": f"{anio + (1 if i % 2 == 0 else 2)}-12-31",
                "estado": estado,
                "centro_costo_responsable": f"CC-{'PRO' if tipo != 'Planta' else 'PLA'}-{1 + (i % 4):03d}",
            }
        )
    df = pd.DataFrame(filas)
    assert len(df) == 45
    return df


def crear_dim_contratista(rng: np.random.Generator) -> pd.DataFrame:
    filas: list[dict[str, Any]] = []
    for i in range(25):
        especialidad = ESPECIALIDADES[i % len(ESPECIALIDADES)]
        nombre = f"Contratistas {NOMBRES_PROVEEDOR[i]} {SUFIJOS_PROVEEDOR[i % len(SUFIJOS_PROVEEDOR)]} S.A.C."
        filas.append(
            {
                "id_contratista": f"CT-{i + 1:03d}",
                "razon_social": nombre,
                "especialidad": especialidad,
                "tipo_contrato": "Precio unitario (PU)" if i % 3 else "Suma alzada",
                "ruc": f"20{100000000 + i * 731:09d}",
                "contacto": RESPONSABLES[(i + 5) % len(RESPONSABLES)],
                "telefono": f"+51 9{rng.integers(10, 99)} {rng.integers(100, 999)} {rng.integers(100, 999)}",
                "estado": "Activo" if i < 21 else "Suspendido",
            }
        )
    return pd.DataFrame(filas)


def crear_dim_proveedor(rng: np.random.Generator) -> pd.DataFrame:
    rubros = list(FAMILIAS_MATERIAL.keys()) + ["Servicios", "Mano de obra", "Seguros", "Otros"]
    filas: list[dict[str, Any]] = []
    for i in range(300):
        nombre = f"{NOMBRES_PROVEEDOR[i % len(NOMBRES_PROVEEDOR)]} {SUFIJOS_PROVEEDOR[(i // len(NOMBRES_PROVEEDOR)) % len(SUFIJOS_PROVEEDOR)]} S.A.C."
        # añade un número para garantizar nombres únicos
        nombre = f"{nombre[:-6]} {i // 10 + 1:02d} S.A.C."
        rubro = rubros[i % len(rubros)]
        filas.append(
            {
                "id_proveedor": f"PR-{i + 1:04d}",
                "nombre": nombre,
                "rubro": rubro,
                "ruc": f"20{200000000 + i * 997:09d}",
                "calificacion": rng.choice(["A", "B", "C"], p=[0.2, 0.55, 0.25]),
                "pais": "Perú",
                "estado": "Activo" if i < 280 else "Inactivo",
            }
        )
    return pd.DataFrame(filas)


def crear_dim_material(rng: np.random.Generator) -> pd.DataFrame:
    variantes = {
        "Explosivos": ["Emulsión encartuchada 32 mm", "ANFO granulado", "Dinamita 65%", "Booster 450 g", "Mecha lenta 2.4 m", "Detonador electrónico 500 ms"],
        "Aceros de perforación": ["Barra MF 12 pies", "Barra MF 14 pies", "Broca de 45 mm", "Broca de 51 mm", "Adaptador shank", "Culata"],
        "Pernos": ["Perno helicoidal 2.4 m", "Perno Split Set 2.4 m", "Perno expansión 3.0 m", "Perno de anclaje 1.8 m"],
        "Shotcrete": ["Shotcrete seco 42 MPa", "Cemento Portland tipo V", "Arena lavada", "Fibra de acero 30 kg", "Malla electrosoldada 100x100"],
        "EPP": ["Casco de seguridad", "Respirador 3M", "Guantes de cuero", "Botas de seguridad", "Lentes de seguridad", "Chaleco reflectivo", "Arnés de seguridad"],
        "Reactivos de planta": ["Xantato Z-11", "Aerofloat 208", "Sulfato de zinc", "Cal hidratada", "Floculante aniónico", "Espumante MIBC"],
        "Lubricantes": ["Aceite motor 15W-40", "Aceite hidráulico ISO 68", "Grasa EP2", "Refrigerante", "Aceite de transmisión"],
        "Combustibles": ["Diésel B5", "Gasolina 90 octanos", "GLP industrial", "Kerosene", "AdBlue"],
        "Repuestos": ["Kit de mantenimiento", "Bomba hidráulica", "Filtro de aire", "Filtro de aceite", "Rueda de soporte", "Motor eléctrico", "Sello mecánico", "Rodamiento", "Manguera hidráulica", "Tarjeta electrónica"],
        "Tuberías": ["Tubería HDPE 6\"", "Tubería de acero 4\"", "Codo 90°", "Válvula de bola", "Unión universal"],
        "Equipos": ["Scoop 14 yd3", "Jumbo de perforación", "Camión minero 30 t", "Bomba de pulpa", "Compresora de tornillo", "Chancadora de quijada", "Molino de bolas"],
        "Instrumentación": ["Sensor de presión", "Flujómetro", "Medidor de nivel", "Variador de frecuencia", "PLC", "Transmisor de temperatura"],
        "Obras civiles": ["Concreto premezclado", "Acero de construcción", "Encofrado metálico", "Geomembrana HDPE", "Tubería de concreto"],
    }
    filas: list[dict[str, Any]] = []
    for i in range(400):
        familia = list(FAMILIAS_MATERIAL.keys())[i % len(FAMILIAS_MATERIAL)]
        unidad, (pmin, pmax) = FAMILIAS_MATERIAL[familia]
        descripcion = variantes[familia][i % len(variantes[familia])]
        precio = float(np.round(rng.uniform(pmin, pmax) * rng.lognormal(0, 0.15), 2))
        filas.append(
            {
                "id_material": f"MT-{i + 1:04d}",
                "descripcion": descripcion,
                "familia": familia,
                "unidad": unidad,
                "precio_base": precio,
                "stock_min": int(rng.integers(5, 300)),
                "lead_time_dias": int(rng.integers(3, 60)),
                "criticidad": rng.choice(["Alta", "Media", "Baja"], p=[0.25, 0.5, 0.25]),
            }
        )
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# PRODUCCIÓN
# ---------------------------------------------------------------------------
def generar_precios_metales(cfg: dict[str, Any], periodos: list[str], rng: np.random.Generator) -> pd.DataFrame:
    filas = []
    precios = {m: cfg["metales"][m]["precio_base"] for m in cfg["metales"]}
    for periodo in periodos:
        fila = {"periodo": periodo}
        for metal, params in cfg["metales"].items():
            # camino aleatorio con reversión suave a la media
            base = params["precio_base"]
            vol = params["volatilidad_mensual_pct"]
            precios[metal] = float(np.clip(precios[metal] * (1 + rng.normal(0, vol)) + 0.05 * (base - precios[metal]), base * 0.65, base * 1.45))
            fila[f"precio_{metal}"] = round(precios[metal], 2)
        filas.append(fila)
    return pd.DataFrame(filas)


def generar_produccion_mensual(cfg: dict[str, Any], rng: np.random.Generator) -> pd.DataFrame:
    periodos = _periodos(2023, 2027)
    precios = generar_precios_metales(cfg, periodos, rng)
    prod_cfg = cfg["produccion"]
    filas: list[dict[str, Any]] = []
    for i, periodo in enumerate(periodos):
        anio, mes = map(int, periodo.split("-"))
        dias = _dias_del_mes(anio, mes)
        crecimiento = (1 + prod_cfg["crecimiento_anual_pct"]) ** (anio - 2023)
        factor_parada = prod_cfg["factor_parada_produccion"] if mes in prod_cfg["meses_parada_planta"] else 1.0
        factor_lluvia = 0.97 if mes in {1, 2, 12} else 1.0
        plan = prod_cfg["t_dia_base"] * dias * crecimiento * factor_parada * factor_lluvia
        plan *= 1 + rng.normal(0, 0.025)  # ruido del plan
        plan = max(plan, 1000)

        # Real: solo hasta octubre 2026. Nov-dic 2026 y 2027 quedan como plan/forecast.
        es_forecast = (anio == 2026 and mes >= 11) or anio == 2027
        if es_forecast:
            real = np.nan
            tratadas = plan
        else:
            real = plan * float(np.clip(1 + rng.normal(0, 0.055), 0.82, 1.18))
            # perturbaciones puntuales (huelgas, fallas, clima)
            if rng.random() < 0.05:
                real *= rng.uniform(0.78, 0.9)
            tratadas = real
        extraidas = tratadas * rng.uniform(1.03, 1.07)

        leyes = {}
        for metal, campo in [("au", "au_g_pt"), ("ag", "ag_g_pt"), ("pb", "pb_pct"), ("zn", "zn_pct"), ("cu", "cu_pct")]:
            base = prod_cfg["leyes_cabeza_promedio"][campo]
            sigma = prod_cfg["sigma_leyes_relativo"]
            leyes[metal] = max(base * (1 + rng.normal(0, sigma)), base * 0.55)

        recuperaciones = {}
        for metal, (rmin, rmax) in prod_cfg["recuperaciones"].items():
            recuperaciones[metal] = float(rng.uniform(rmin, rmax))

        # finos contenidos y pagables
        oz_au = tratadas * leyes["au"] / 31.1034768 * recuperaciones["au"]
        oz_ag = tratadas * leyes["ag"] / 31.1034768 * recuperaciones["ag"]
        t_pb = tratadas * leyes["pb"] / 100 * recuperaciones["pb"]
        t_zn = tratadas * leyes["zn"] / 100 * recuperaciones["zn"]
        t_cu = tratadas * leyes["cu"] / 100 * recuperaciones["cu"]

        p = precios.iloc[i]
        valor_metal = (
            oz_au * p["precio_au"]
            + oz_ag * p["precio_ag"]
            + t_pb * p["precio_pb"]
            + t_zn * p["precio_zn"]
            + t_cu * p["precio_cu"]
        )
        au_eq_oz = valor_metal / p["precio_au"]

        metros_avance = 218 * crecimiento * factor_parada ** 0.25 * (1 + rng.normal(0, 0.09))
        m3_relleno = extraidas / prod_cfg["densidad_roca_t_m3"] * prod_cfg["factor_relleno"] * (1 + rng.normal(0, 0.06))
        m_perforados = 1850 * crecimiento * (1 + rng.normal(0, 0.08))
        factor_potencia = 0.42 * (1 + rng.normal(0, 0.1))

        filas.append(
            {
                "periodo": periodo,
                "anio": anio,
                "mes": mes,
                "t_extraidas": round(extraidas, 1),
                "t_tratadas": round(tratadas, 1),
                "t_tratadas_plan": round(plan, 1),
                "ley_au_g_pt": round(leyes["au"], 3),
                "ley_ag_g_pt": round(leyes["ag"], 2),
                "ley_pb_pct": round(leyes["pb"], 3),
                "ley_zn_pct": round(leyes["zn"], 3),
                "ley_cu_pct": round(leyes["cu"], 4),
                "rec_au": round(recuperaciones["au"], 4),
                "rec_ag": round(recuperaciones["ag"], 4),
                "rec_pb": round(recuperaciones["pb"], 4),
                "rec_zn": round(recuperaciones["zn"], 4),
                "rec_cu": round(recuperaciones["cu"], 4),
                "oz_au": round(oz_au, 1),
                "oz_ag": round(oz_ag, 1),
                "t_pb": round(t_pb, 1),
                "t_zn": round(t_zn, 1),
                "t_cu": round(t_cu, 1),
                "au_eq_oz": round(au_eq_oz, 1),
                "valor_metal_usd": round(valor_metal, 2),
                "precio_au": p["precio_au"],
                "precio_ag": p["precio_ag"],
                "precio_pb": p["precio_pb"],
                "precio_zn": p["precio_zn"],
                "precio_cu": p["precio_cu"],
                "metros_avance": round(metros_avance, 1),
                "m3_relleno": round(m3_relleno, 1),
                "m_perforados": round(m_perforados, 1),
                "factor_potencia_kg_t": round(factor_potencia, 3),
                "es_forecast": bool(es_forecast),
            }
        )
    return pd.DataFrame(filas)


def generar_produccion_diaria(cfg: dict[str, Any], rng: np.random.Generator) -> pd.DataFrame:
    periodos = _periodos(2023, 2026)
    filas: list[dict[str, Any]] = []
    for periodo in periodos:
        anio, mes = map(int, periodo.split("-"))
        dias = _dias_del_mes(anio, mes)
        base = cfg["produccion"]["t_dia_base"] * (1.025 ** (anio - 2023))
        if mes in cfg["produccion"]["meses_parada_planta"]:
            base *= cfg["produccion"]["factor_parada_produccion"]
        for dia in range(1, dias + 1):
            t = max(200, base * (1 + rng.normal(0, 0.08)))
            filas.append(
                {
                    "fecha": pd.Timestamp(anio, mes, dia),
                    "anio": anio,
                    "mes": mes,
                    "periodo": periodo,
                    "t_diaria": round(t, 1),
                    "ley_au_g_pt": round(2.5 * (1 + rng.normal(0, 0.12)), 3),
                    "disponibilidad_planta": round(float(np.clip(rng.normal(0.92, 0.03), 0.75, 0.99)), 4),
                    "utilizacion_planta": round(float(np.clip(rng.normal(0.87, 0.04), 0.65, 0.99)), 4),
                    "turno": "Día" if dia % 2 else "Noche",
                    "id_cc": f"CC-MIN-{1 + (dia % 20):03d}",
                }
            )
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# PRESUPUESTO
# ---------------------------------------------------------------------------
def construir_combos(dim_cc: pd.DataFrame, dim_elemento: pd.DataFrame, dim_wbs: pd.DataFrame, cfg: dict[str, Any], rng: np.random.Generator) -> pd.DataFrame:
    """Selecciona ~1,000 combinaciones CC-elemento-WBS que forman el plan de cuentas."""
    filas: list[dict[str, Any]] = []
    wbs_por_tipo = {t: g["id_wbs"].to_numpy() for t, g in dim_wbs.groupby("tipo")}
    todos_wbs = dim_wbs["id_wbs"].to_numpy()

    for _, cc in dim_cc.iterrows():
        categorias = CATEGORIAS_POR_AREA[cc["area"]]
        candidatos = dim_elemento[dim_elemento["categoria"].isin(categorias)].copy()
        pesos = candidatos["categoria"].map(PESO_CATEGORIA).fillna(0.5).to_numpy()
        n = int(np.clip(rng.integers(11, 16), 8, len(candidatos)))
        idx = rng.choice(candidatos.index.to_numpy(), size=n, replace=False, p=pesos / pesos.sum())
        seleccion = dim_elemento.loc[idx].copy()

        # Fuerza al menos un elemento CAPEX en áreas donde se ejecutan inversiones
        if cc["area"] in {"Mina", "Planta", "Mantenimiento", "Seguridad", "Medio Ambiente", "Proyectos"}:
            if not seleccion["es_capex"].any():
                capex = dim_elemento[dim_elemento["es_capex"]]
                extra = capex.sample(1, random_state=int(rng.integers(0, 1_000_000)))
                seleccion = pd.concat([seleccion, extra], ignore_index=True)

        for _, el in seleccion.drop_duplicates("id_elemento").iterrows():
            es_capex = bool(el["es_capex"])
            if es_capex:
                if el["subcategoria"] in {"Relaves"}:
                    wbs = dim_wbs.loc[dim_wbs["nombre_proyecto"].str.contains("relaves", case=False), "id_wbs"].iloc[0]
                elif el["subcategoria"] in {"Ventilación"}:
                    wbs = dim_wbs.loc[dim_wbs["nombre_proyecto"].str.contains("ventilación", case=False), "id_wbs"].iloc[0]
                elif el["subcategoria"] in {"Exploración"}:
                    wbs = wbs_por_tipo.get("Exploración", todos_wbs)[0]
                elif el["subcategoria"] in {"Sostenimiento"}:
                    wbs = wbs_por_tipo.get("Sostenimiento", todos_wbs)[0]
                else:
                    wbs = wbs_por_tipo.get("Desarrollo mina", todos_wbs)[0] if cc["area"] in {"Mina", "Proyectos"} else rng.choice(todos_wbs)
                wbs = str(wbs)
            else:
                wbs = None

            filas.append(
                {
                    "id_cc": cc["id_cc"],
                    "area": cc["area"],
                    "proceso": cc["proceso"],
                    "id_elemento": el["id_elemento"],
                    "elemento": el["nombre"],
                    "categoria": el["categoria"],
                    "subcategoria": el["subcategoria"],
                    "tipo_costo": el["tipo_costo"],
                    "naturaleza": el["naturaleza"],
                    "id_wbs": wbs,
                    "factor_area": next(p for a, _, p in AREAS_CC if a == cc["area"]),
                    "factor_categoria": PESO_CATEGORIA[el["categoria"]],
                    "factor_elemento": float(rng.lognormal(0, 0.30)),
                }
            )
    combos = pd.DataFrame(filas).drop_duplicates(["id_cc", "id_elemento", "id_wbs"]).reset_index(drop=True)
    combos["monto_base_2024"] = combos["factor_area"] * combos["factor_categoria"] * combos["factor_elemento"]
    combos["monto_base_2024"] *= np.where(combos["naturaleza"] == "CAPEX", 2.6, 1.0)

    # Calibra para que el total 2024 coincida con los objetivos del YAML
    objetivo_opex = float(cfg["presupuesto"]["objetivo_opex_usd_2024"])
    objetivo_capex = float(cfg["presupuesto"]["objetivo_capex_usd_2024"])
    for nat, objetivo in [("OPEX", objetivo_opex), ("CAPEX", objetivo_capex)]:
        mask = combos["naturaleza"] == nat
        if mask.any():
            combos.loc[mask, "monto_base_2024"] *= objetivo / combos.loc[mask, "monto_base_2024"].sum()
    combos["monto_base_2024"] = combos["monto_base_2024"].round(2)
    return combos


def _pesos_mensuales(combos: pd.DataFrame, produccion: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    """Calcula el peso de cada mes (suma 1 por combo-año) según drivers y estacionalidad."""
    prod = produccion[["anio", "mes", "periodo", "t_tratadas_plan"]].copy()
    prod["plan_index"] = prod.groupby("anio")["t_tratadas_plan"].transform(lambda s: s / s.mean())
    peso_base = combos[["id_cc", "id_elemento", "tipo_costo", "categoria", "naturaleza"]].copy()
    filas = peso_base.merge(prod, how="cross")
    variable = np.where(filas["tipo_costo"] == "Variable", 1.0, 0.35)
    filas["factor_volumen"] = variable * filas["plan_index"] + (1 - variable)
    # lluvias: mayor energía y combustible dic-mar
    lluvia = np.where(filas["mes"].isin([12, 1, 2, 3]), 1.10, np.where(filas["mes"] == 4, 1.05, 1.0))
    filas["factor_clima"] = np.where(filas["categoria"].isin(["Energía", "Combustibles"]), lluvia, 1.0)
    # mantenimiento mayor en marzo y setiembre: repuestos y servicios suben
    parada = np.where(filas["mes"].isin(cfg["produccion"]["meses_parada_planta"]), cfg["produccion"]["factor_parada_costos_mayor"], 1.0)
    filas["factor_mantenimiento"] = np.where(filas["categoria"].isin(["Repuestos", "Servicios"]), parada, 1.0)
    filas["peso"] = filas["factor_volumen"] * filas["factor_clima"] * filas["factor_mantenimiento"]
    filas["peso"] = filas.groupby(["id_cc", "id_elemento", "anio"])["peso"].transform(lambda s: s / s.sum())
    return filas[["id_cc", "id_elemento", "anio", "mes", "periodo", "peso"]]


def generar_presupuesto(combos: pd.DataFrame, produccion: pd.DataFrame, cfg: dict[str, Any], rng: np.random.Generator) -> pd.DataFrame:
    pesos = _pesos_mensuales(combos, produccion, cfg)
    base = combos[["id_cc", "area", "id_elemento", "elemento", "categoria", "tipo_costo", "naturaleza", "id_wbs", "monto_base_2024"]]
    df = pesos.merge(base, on=["id_cc", "id_elemento"], how="left")
    df["factor_anual"] = df["anio"].map(cfg["presupuesto"]["factor_anual_presupuesto"]).astype(float)
    df["monto"] = df["monto_base_2024"] * df["factor_anual"] * df["peso"]
    df = df[df["anio"].between(2024, 2027)].copy()

    # Versiones presupuestales: Aprobado, Revisado, Propuesta
    versiones = cfg["presupuesto"]["versiones"]
    filas: list[pd.DataFrame] = []
    for anio, lista_versiones in versiones.items():
        sub = df[df["anio"] == int(anio)].copy()
        for version in lista_versiones:
            ajuste = pd.Series(1.0, index=sub.index)
            if version == "Revisado":
                # 60 % de las partidas se revisan ligeramente (suplementos/reducciones)
                mask = rng.random(len(sub)) < 0.60
                ajuste = pd.Series(np.where(mask, rng.normal(1.01, 0.035, len(sub)), 1.0), index=sub.index)
            elif version == "Propuesta":
                ajuste = pd.Series(rng.normal(1.02, 0.02, len(sub)), index=sub.index)
            out = sub.copy()
            out["version"] = version
            out["monto_presupuesto_inicial"] = (out["monto"] * ajuste).round(2)
            out["monto_presupuesto"] = out["monto_presupuesto_inicial"]
            filas.append(out)
    ppto = pd.concat(filas, ignore_index=True)
    ppto = ppto.rename(columns={"elemento": "nombre_elemento"})
    ppto["periodo"] = ppto["anio"].astype(str) + "-" + ppto["mes"].astype(str).str.zfill(2)
    ppto["version_vigente"] = ppto.groupby(["anio", "id_cc", "id_elemento", "id_wbs"], dropna=False)["version"].transform(
        lambda s: s == ("Revisado" if "Revisado" in set(s) else s.iloc[0])
    )
    return ppto


def _ppto_para_real(ppto: pd.DataFrame) -> pd.DataFrame:
    """Selecciona la versión vigente (Revisado si existe) para comparar contra el real."""
    p = ppto.copy()
    p["prioridad"] = p["version"].map({"Aprobado": 1, "Revisado": 2, "Propuesta": 0}).fillna(0)
    idx = p.groupby(["anio", "mes", "id_cc", "id_elemento", "id_wbs"], dropna=False)["prioridad"].idxmax()
    return p.loc[idx].reset_index(drop=True)


# ---------------------------------------------------------------------------
# REAL (transacciones tipo SAP CO)
# ---------------------------------------------------------------------------
def _multiplicadores_eventos(df: pd.DataFrame, cfg: dict[str, Any], dim_wbs: pd.DataFrame) -> pd.Series:
    """Aplica los eventos sembrados del YAML (historia del dataset)."""
    mult = pd.Series(1.0, index=df.index)
    per = df["periodo"]

    # 1) Alza del diésel: +12 % en combustibles abr-jun 2025
    mask = (df["categoria"] == "Combustibles") & per.isin(["2025-04", "2025-05", "2025-06"])
    mult.loc[mask] *= 1.12

    # 2) Mala calidad de roca N-750: +20 % en sostenimiento jul-dic 2025
    mask = (
        df["nombre_cc"].str.contains("N-750", na=False)
        & df["nombre_elemento"].str.contains("Shotcrete|Perno|Malla|Sostenimiento", case=False, regex=True, na=False)
        & (per >= "2025-07")
        & (per <= "2025-12")
    )
    mult.loc[mask] *= 1.20

    # 3) Renegociación de transporte: -8 % desde jul-2025
    mask = df["nombre_elemento"].str.contains("transporte", case=False, na=False) & (per >= "2025-07") & (df["categoria"] == "Contratistas")
    mult.loc[mask] *= 0.92

    # 4) Proyecto CAPEX con retraso y sobrecosto: +15 % desde 2026
    wbs_relleno = dim_wbs.loc[dim_wbs["nombre_proyecto"].str.contains("relleno en pasta", case=False), "id_wbs"]
    if len(wbs_relleno):
        mask = (df["naturaleza"] == "CAPEX") & (df["id_wbs"] == wbs_relleno.iloc[0]) & (per >= "2026-01")
        mult.loc[mask] *= 1.15
    return mult


def generar_real(
    combos: pd.DataFrame,
    ppto: pd.DataFrame,
    dim_cc: pd.DataFrame,
    dim_elemento: pd.DataFrame,
    dim_wbs: pd.DataFrame,
    produccion: pd.DataFrame,
    cfg: dict[str, Any],
    rng: np.random.Generator,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Genera el real mensual (targets) y luego lo abre en transacciones diarias."""
    # Presupuesto vigente para 2024-2026
    ppto_vig = _ppto_para_real(ppto)
    ppto_vig = ppto_vig[ppto_vig["anio"].between(2024, 2026)]
    ppto_vig = ppto_vig[["anio", "mes", "periodo", "id_cc", "id_elemento", "id_wbs", "nombre_elemento", "categoria", "tipo_costo", "naturaleza", "monto_presupuesto"]]

    # 2023 no tiene presupuesto: se construye una base proxy con el catálogo de combos
    prod_2023 = produccion[produccion["anio"] == 2023][["mes", "periodo", "t_tratadas_plan"]]
    base23 = combos[["id_cc", "area", "id_elemento", "elemento", "categoria", "tipo_costo", "naturaleza", "id_wbs", "monto_base_2024"]].copy()
    base23["anio"] = 2023
    base23 = base23.merge(prod_2023, how="cross")
    base23["plan_index"] = base23.groupby("anio")["t_tratadas_plan"].transform(lambda s: s / s.mean())
    variable = np.where(base23["tipo_costo"] == "Variable", 1.0, 0.35)
    base23["factor_volumen"] = variable * base23["plan_index"] + (1 - variable)
    base23["peso"] = base23["factor_volumen"]
    base23["peso"] = base23.groupby(["id_cc", "id_elemento"])["peso"].transform(lambda s: s / s.sum())
    base23["monto_presupuesto"] = base23["monto_base_2024"] * cfg["presupuesto"]["factor_anual_presupuesto"][2023] * base23["peso"]
    base23 = base23.rename(columns={"elemento": "nombre_elemento"})
    base23 = base23[["anio", "mes", "periodo", "id_cc", "id_elemento", "id_wbs", "nombre_elemento", "categoria", "tipo_costo", "naturaleza", "monto_presupuesto"]]

    base = pd.concat([base23, ppto_vig], ignore_index=True)
    # 2026 solo real ene-oct
    base = base[(base["anio"] < 2026) | ((base["anio"] == 2026) & (base["mes"] <= cfg["periodos"]["meses_real_anio_curso"]))]
    base = base[base["periodo"] <= "2026-10"].copy()

    base = base.merge(dim_cc[["id_cc", "nombre"]].rename(columns={"nombre": "nombre_cc"}), on="id_cc", how="left")
    prod_map = produccion.set_index("periodo")[["t_tratadas", "t_tratadas_plan"]].to_dict("index")
    base["t_real"] = base["periodo"].map(lambda p: prod_map[p]["t_tratadas"])
    base["t_plan"] = base["periodo"].map(lambda p: prod_map[p]["t_tratadas_plan"])
    base["factor_vol_real"] = np.where(
        base["tipo_costo"] == "Variable",
        base["t_real"] / base["t_plan"],
        0.35 * base["t_real"] / base["t_plan"] + 0.65,
    )
    eficiencia = base["categoria"].map(cfg["presupuesto"]["eficiencia_real_por_categoria"]).fillna(1.0)
    base["ruido"] = np.clip(rng.normal(1.0, 0.045, len(base)), 0.82, 1.18)
    base["evento"] = _multiplicadores_eventos(base, cfg, dim_wbs)
    base["monto_real"] = (base["monto_presupuesto"] * eficiencia * base["factor_vol_real"] * base["ruido"] * base["evento"]).round(2)
    base = base[base["monto_real"] > 0].reset_index(drop=True)

    # --- Expansión a transacciones diarias ---------------------------------
    rangos = {
        "Mano de obra": (2, 5),
        "Contratistas": (4, 9),
        "Materiales": (5, 13),
        "Combustibles": (4, 9),
        "Energía": (2, 4),
        "Repuestos": (3, 8),
        "Servicios": (3, 8),
        "Depreciación": (1, 2),
        "Seguros": (1, 1),
        "Otros": (2, 6),
    }
    lo = base["categoria"].map(lambda c: rangos[c][0]).to_numpy()
    hi = base["categoria"].map(lambda c: rangos[c][1]).to_numpy()
    counts = rng.integers(lo, hi + 1)
    idx_rep = np.repeat(np.arange(len(base)), counts)
    tx = base.iloc[idx_rep].reset_index(drop=True)
    w = rng.gamma(2.5, 1.0, len(tx))
    suma = pd.Series(w).groupby(idx_rep).transform("sum").to_numpy()
    tx["monto_usd"] = (tx["monto_real"].to_numpy() * w / suma).round(2)
    tx = tx.drop(columns=["monto_real", "monto_presupuesto", "factor_vol_real", "ruido", "evento", "t_real", "t_plan"])

    dias_map = {p: _dias_del_mes(int(p[:4]), int(p[5:])) for p in tx["periodo"].unique()}
    dias = tx["periodo"].map(dias_map).to_numpy()
    dia_uniforme = rng.integers(1, dias + 1)
    dia_sesgado = dias - rng.integers(0, 9, len(tx))
    dia = np.where(rng.random(len(tx)) < 0.45, dia_sesgado, dia_uniforme).astype(int)
    fecha = pd.to_datetime(tx["periodo"] + "-01") + pd.to_timedelta(dia - 1, unit="D")

    # Facturas tardías: 4 % de transacciones se reconocen el mes siguiente
    mask_tardia = (tx["periodo"] <= "2026-09") & (rng.random(len(tx)) < cfg["eventos_sembrados"][4].get("pct_desplazadas", 0.04))
    fecha = fecha.where(~mask_tardia, fecha + pd.offsets.DateOffset(months=1))
    tx["fecha"] = fecha
    tx["es_provision"] = mask_tardia

    # Tipos de cambio mensuales
    fx = {}
    for p in tx["periodo"].unique():
        anio, mes = map(int, p.split("-"))
        fx[p] = float(cfg["fx"]["pen_usd_base"] * (1 + 0.012 * np.sin((anio * 12 + mes) / 3) + rng.normal(0, 0.008)))
    tx["tipo_cambio"] = tx["periodo"].map(fx).round(4)
    tx["monto_pen"] = (tx["monto_usd"] * tx["tipo_cambio"]).round(2)

    # Asignación de proveedor / contratista / material
    dim_contr = crear_dim_contratista(rng) if "dim_contratista" not in globals() else globals()["dim_contratista"]
    dim_prov = globals().get("dim_proveedor")
    dim_mat = globals().get("dim_material")
    assert dim_prov is not None and dim_mat is not None
    proveedores = dim_prov["id_proveedor"].to_numpy()
    contratistas = dim_contr["id_contratista"].to_numpy()
    materiales = dim_mat["id_material"].to_numpy()

    tx["id_proveedor"] = rng.choice(proveedores, len(tx))
    tx.loc[tx["categoria"].isin(CATEGORIAS_SIN_PROVEEDOR), "id_proveedor"] = None
    tx["id_contratista"] = None
    mask_ct = tx["categoria"].isin(CATEGORIAS_CONTRATISTA)
    tx.loc[mask_ct, "id_contratista"] = rng.choice(contratistas, int(mask_ct.sum()))
    tx.loc[mask_ct, "id_proveedor"] = None
    tx["id_material"] = None
    mask_mat = tx["categoria"].isin(CATEGORIAS_MATERIAL)
    tx.loc[mask_mat, "id_material"] = rng.choice(materiales, int(mask_mat.sum()))

    # Unidades, cantidades y precios unitarios aproximados
    tx["unidad"] = tx["categoria"].map(UNIDAD_POR_CATEGORIA)
    precio_ref = {
        "Mano de obra": 18.0,
        "Contratistas": 38.0,
        "Materiales": 6.0,
        "Combustibles": 1.35,
        "Energía": 0.11,
        "Repuestos": 420.0,
        "Servicios": 1.0,
        "Depreciación": 1.0,
        "Seguros": 1.0,
        "Otros": 1.0,
    }
    factor_precio = np.where(tx["categoria"].isin(["Materiales", "Combustibles", "Repuestos"]), rng.lognormal(0, 0.35, len(tx)), 1.0)
    tx["precio_unitario"] = (tx["categoria"].map(precio_ref) * factor_precio).round(4)
    tx["cantidad"] = np.where(tx["unidad"].isin(["mes", "servicio"]), 1.0, (tx["monto_usd"] / tx["precio_unitario"]).round(3))
    # para servicios/mano de obra el unitario no es un precio físico perfecto, pero es coherente
    tx["cantidad"] = tx["cantidad"].replace([np.inf, -np.inf], np.nan).fillna(1.0)

    # Documentos y textos
    n = len(tx)
    tx = tx.sort_values("fecha").reset_index(drop=True)
    tx["id_transaccion"] = [f"TX-{i + 1:07d}" for i in range(n)]
    clases = {
        "Mano de obra": "Planilla",
        "Depreciación": "Asiento",
        "Seguros": "Póliza",
        "Contratistas": "Factura",
        "Materiales": "Factura",
        "Combustibles": "Factura",
        "Repuestos": "Factura",
        "Energía": "Factura",
        "Servicios": "Factura",
        "Otros": "Asiento",
    }
    tx["clase_documento"] = np.where(tx["es_provision"], "Provisión", tx["categoria"].map(clases).fillna("Asiento"))
    tx["numero_documento"] = np.where(
        tx["clase_documento"] == "Factura",
        "F" + pd.Series(rng.integers(10000000, 99999999, n)).astype(str),
        np.where(tx["clase_documento"] == "Planilla", "PL" + pd.Series(rng.integers(100000, 999999, n)).astype(str), "AS" + pd.Series(rng.integers(100000, 999999, n)).astype(str)),
    )
    tx["texto"] = tx["nombre_elemento"] + " | " + tx["nombre_cc"] + " | " + tx["periodo"]
    tx["origen_dato"] = "SAP CO (simulado)"

    # Outliers / errores de imputación intencionales
    cant_out = int(cfg["eventos_sembrados"][5].get("cantidad", 20))
    rango_out = cfg["eventos_sembrados"][5].get("multiplicador_rango", [4.0, 15.0])
    idx_out = rng.choice(len(tx), size=min(cant_out, len(tx)), replace=False)
    tx.loc[idx_out, "monto_usd"] = (tx.loc[idx_out, "monto_usd"] * rng.uniform(rango_out[0], rango_out[1], len(idx_out))).round(2)
    tx.loc[idx_out, "monto_pen"] = (tx.loc[idx_out, "monto_usd"] * tx.loc[idx_out, "tipo_cambio"]).round(2)
    tx.loc[idx_out, "texto"] = tx.loc[idx_out, "texto"] + " | POSIBLE ERROR DE IMPUTACIÓN"

    cols = [
        "id_transaccion", "fecha", "anio", "mes", "periodo", "id_cc", "nombre_cc", "id_elemento", "nombre_elemento",
        "categoria", "tipo_costo", "naturaleza", "id_wbs", "id_proveedor", "id_contratista", "id_material",
        "monto_usd", "monto_pen", "tipo_cambio", "cantidad", "unidad", "precio_unitario",
        "numero_documento", "clase_documento", "texto", "es_provision", "origen_dato",
    ]
    tx = tx[cols]
    return tx, base[["anio", "mes", "periodo", "id_cc", "id_elemento", "id_wbs", "monto_real"]]


# ---------------------------------------------------------------------------
# MOVIMIENTOS PRESUPUESTALES
# ---------------------------------------------------------------------------
def generar_movimientos(combos: pd.DataFrame, cfg: dict[str, Any], rng: np.random.Generator) -> pd.DataFrame:
    periodos = _periodos(2024, 2027)
    justificaciones = {
        "Suplemento": [
            "Mayor consumo de sostenimiento por calidad de roca",
            "Alza del precio del diésel y lubricantes",
            "Ampliación de alcance del proyecto de ventilación",
            "Horas extra por campaña de producción",
            "Mayor tarifa de transporte de mineral",
            "Reposición de equipos por falla mayor",
        ],
        "Transferencia": [
            "Reasignación de presupuesto entre niveles de mina",
            "Transferencia de mantenimiento a operaciones",
            "Ajuste de partida por cambio de prioridad",
            "Cobertura de gasto de seguridad con presupuesto de G&A",
            "Reasignación por parada programada de planta",
        ],
        "Reducción": [
            "Ahorro por renegociación de contrato",
            "Menor actividad de exploración",
            "Eficiencia en consumo de reactivos",
            "Postergación de proyecto no crítico",
            "Ajuste por menor producción",
        ],
    }
    filas: list[dict[str, Any]] = []
    for i in range(3000):
        periodo = rng.choice(periodos)
        anio, mes = map(int, periodo.split("-"))
        tipo = rng.choice(["Suplemento", "Transferencia", "Reducción"], p=[0.40, 0.45, 0.15])
        cc_o = combos.sample(1, random_state=int(rng.integers(0, 1_000_000))).iloc[0]
        cc_d = combos.sample(1, random_state=int(rng.integers(0, 1_000_000))).iloc[0]
        monto = round(float(rng.uniform(1_000, 15_000 if tipo == "Suplemento" else 10_000)), 2)
        estado = rng.choice(["Aprobado", "Pendiente", "Rechazado"], p=[0.72, 0.20, 0.08])
        fila = {
            "id_movimiento": f"MOV-{i + 1:05d}",
            "fecha": pd.Timestamp(anio, mes, int(rng.integers(1, _dias_del_mes(anio, mes) + 1))),
            "periodo": periodo,
            "anio": anio,
            "mes": mes,
            "tipo": tipo,
            "cc_origen": None,
            "cc_destino": None,
            "elemento_origen": None,
            "elemento_destino": None,
            "monto": monto,
            "moneda": "USD",
            "justificacion": rng.choice(justificaciones[tipo]),
            "aprobador": rng.choice(APROBADORES),
            "estado": estado,
            "referencia": f"RM-{anio}-{i + 1:04d}",
        }
        if tipo == "Suplemento":
            fila.update({"cc_destino": cc_d["id_cc"], "elemento_destino": cc_d["id_elemento"]})
        elif tipo == "Reducción":
            fila.update({"cc_origen": cc_o["id_cc"], "elemento_origen": cc_o["id_elemento"]})
        else:
            fila.update({
                "cc_origen": cc_o["id_cc"],
                "cc_destino": cc_d["id_cc"],
                "elemento_origen": cc_o["id_elemento"],
                "elemento_destino": cc_d["id_elemento"],
            })
        filas.append(fila)
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# FORECAST BASELINE
# ---------------------------------------------------------------------------
def generar_forecast_baseline(
    combos: pd.DataFrame,
    ppto: pd.DataFrame,
    real_mensual: pd.DataFrame,
    cfg: dict[str, Any],
    rng: np.random.Generator,
) -> pd.DataFrame:
    ppto_vig = _ppto_para_real(ppto)
    ppto_vig = ppto_vig[["anio", "mes", "periodo", "id_cc", "id_elemento", "id_wbs", "monto_presupuesto"]].copy()
    ppto_vig["id_wbs"] = ppto_vig["id_wbs"].fillna("__OPEX__")
    real = real_mensual.copy()
    real["id_wbs"] = real["id_wbs"].fillna("__OPEX__")

    # Subconjunto representativo de combinaciones (150) para mantener ~40k filas
    combos_sub = combos.sample(n=min(150, len(combos)), random_state=int(cfg["semilla"]))[["id_cc", "id_elemento", "id_wbs", "categoria", "naturaleza"]].copy()
    combos_sub["id_wbs"] = combos_sub["id_wbs"].fillna("__OPEX__")
    filas: list[dict[str, Any]] = []

    for anio in [2025, 2026]:
        max_cierre = 11 if anio == 2025 else cfg["periodos"]["meses_real_anio_curso"]
        for cierre in range(1, max_cierre + 1):
            sub = combos_sub.copy()
            # Real histórico hasta el cierre
            hist = real[(real["anio"] == anio) & (real["mes"] <= cierre)]
            hist_p = hist.pivot_table(index=["id_cc", "id_elemento", "id_wbs"], columns="mes", values="monto_real", aggfunc="sum", fill_value=0.0)
            # Presupuesto del año
            ppto_anio = ppto_vig[ppto_vig["anio"] == anio]
            ppto_p = ppto_anio.pivot_table(index=["id_cc", "id_elemento", "id_wbs"], columns="mes", values="monto_presupuesto", aggfunc="sum", fill_value=0.0)

            for _, fila_combo in sub.iterrows():
                key = (fila_combo["id_cc"], fila_combo["id_elemento"], fila_combo["id_wbs"])
                valores_hist = hist_p.loc[key].to_dict() if key in hist_p.index else {}
                valores_ppto = ppto_p.loc[key].to_dict() if key in ppto_p.index else {}
                if not valores_hist and not valores_ppto:
                    continue
                ultimos = [valores_hist.get(m, 0.0) for m in range(max(1, cierre - 2), cierre + 1)]
                run_rate = float(np.mean([v for v in ultimos if v > 0])) if any(v > 0 for v in ultimos) else 0.0
                real_ytd = float(sum(valores_hist.get(m, 0.0) for m in range(1, cierre + 1)))
                ppto_ytd = float(sum(valores_ppto.get(m, 0.0) for m in range(1, cierre + 1)))
                desempeno = real_ytd / ppto_ytd if ppto_ytd > 0 else 1.0

                for mes_proy in range(cierre + 1, 13):
                    base_ppto = float(valores_ppto.get(mes_proy, 0.0))
                    # método 1: run-rate de los últimos 3 meses
                    val_rr = run_rate * float(np.clip(1 + rng.normal(0, 0.04), 0.8, 1.2))
                    # método 2: presupuesto remanente ajustado por desempeño YTD
                    val_pr = base_ppto * desempeno * float(np.clip(1 + rng.normal(0, 0.03), 0.85, 1.15))
                    for metodo, valor in [("run_rate_3m", val_rr), ("presupuesto_restante", val_pr)]:
                        filas.append({
                            "anio": anio,
                            "periodo_cierre": f"{anio}-{cierre:02d}",
                            "mes_cierre": cierre,
                            "mes_proyectado": mes_proy,
                            "periodo_proyectado": f"{anio}-{mes_proy:02d}",
                            "id_cc": fila_combo["id_cc"],
                            "id_elemento": fila_combo["id_elemento"],
                            "id_wbs": fila_combo["id_wbs"],
                            "categoria": fila_combo["categoria"],
                            "naturaleza": fila_combo["naturaleza"],
                            "monto_forecast": round(max(0.0, valor), 2),
                            "metodo": metodo,
                        })
    out = pd.DataFrame(filas)
    if len(out):
        out["id_wbs"] = out["id_wbs"].replace("__OPEX__", None)
        # ------------------------------------------------------------------
        # Escalado agregado del baseline:
        # la muestra de 150 combinaciones debe reproducir el total mensual del
        # universo completo. Se calcula un factor por versión de cierre, método y
        # mes proyectado, de modo que el baseline tenga un nivel realista.
        # ------------------------------------------------------------------
        real_p = real.groupby(["anio", "mes"])["monto_real"].sum().unstack(fill_value=0.0)
        ppto_p = ppto_vig.groupby(["anio", "mes"])["monto_presupuesto"].sum().unstack(fill_value=0.0)

        def _desempeno(anio: int, cierre: int) -> float:
            if anio not in real_p.index or anio not in ppto_p.index:
                return 1.0
            meses = [m for m in range(1, cierre + 1) if m in real_p.columns]
            r = float(real_p.loc[anio, meses].sum())
            p = float(ppto_p.loc[anio, meses].sum()) if meses else 0.0
            return r / p if p > 0 else 1.0

        for (anio, cierre, metodo, mes), idx in out.groupby(["anio", "mes_cierre", "metodo", "mes_proyectado"]).groups.items():
            if metodo == "run_rate_3m":
                meses_rr = [m for m in range(max(1, cierre - 2), cierre + 1) if anio in real_p.index and m in real_p.columns]
                valores = [float(real_p.loc[anio, m]) for m in meses_rr if real_p.loc[anio, m] > 0]
                objetivo = float(np.mean(valores)) if valores else 0.0
            else:
                base = float(ppto_p.loc[anio, mes]) if (anio in ppto_p.index and mes in ppto_p.columns) else 0.0
                objetivo = base * _desempeno(int(anio), int(cierre))
            actual = float(out.loc[idx, "monto_forecast"].sum())
            if actual > 0 and objetivo > 0:
                out.loc[idx, "monto_forecast"] = (out.loc[idx, "monto_forecast"] * (objetivo / actual)).round(2)
    return out


# ---------------------------------------------------------------------------
# RRHH, EQUIPOS, CONTRATISTAS, PROYECTOS
# ---------------------------------------------------------------------------
def generar_rrhh(cfg: dict[str, Any], dim_cc: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    periodos = _periodos(2023, 2027)
    roles = ["Operador", "Supervisor", "Técnico", "Ayudante", "Geólogo", "Administrativo", "Mantenimiento"]
    areas = dim_cc["area"].unique().tolist()
    filas: list[dict[str, Any]] = []
    for periodo in periodos:
        anio, mes = map(int, periodo.split("-"))
        for area in areas:
            ccs = dim_cc[dim_cc["area"] == area]["id_cc"].tolist()
            for rol in roles:
                for tipo in ["Propia", "Contratista"]:
                    # Dotación alineada al supuesto del YAML: ~213 personas totales
                    # (118 propias + 95 contratistas) para ~60,000 t/mes.
                    dotacion = int(rng.integers(1, 3))
                    horas_base = cfg["dotaciones"]["horas_mes_propia" if tipo == "Propia" else "horas_mes_contratista"]
                    horas_extra = dotacion * horas_base * cfg["dotaciones"]["horas_extra_pct"] * float(np.clip(rng.normal(1, 0.3), 0.2, 2.0))
                    horas = dotacion * horas_base * (1 + rng.normal(0, 0.03))
                    costo_hora = float(rng.uniform(9, 22) if tipo == "Propia" else rng.uniform(11, 28))
                    filas.append({
                        "periodo": periodo,
                        "anio": anio,
                        "mes": mes,
                        "area": area,
                        "id_cc": rng.choice(ccs),
                        "rol": rol,
                        "tipo": tipo,
                        "dotacion": dotacion,
                        "horas_hombre": round(horas, 1),
                        "horas_extra": round(horas_extra, 1),
                        "costo_hora_usd": round(costo_hora, 2),
                        "costo_total_usd": round((horas + horas_extra) * costo_hora, 2),
                        "ausentismo_pct": round(float(np.clip(rng.normal(0.04, 0.015), 0.0, 0.12)), 4),
                        "accidentes": int(rng.poisson(0.15)),
                        "horas_capacitacion": round(float(max(0, rng.normal(2.5, 1.2))), 1),
                    })
    return pd.DataFrame(filas)


def generar_equipos(cfg: dict[str, Any], dim_cc: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    tipos = {
        "Scoop LHD": ("SCOOP", cfg["equipos"]["scoop_lhd"], "diesel"),
        "Jumbo": ("JUMBO", cfg["equipos"]["jumbo_perforacion"], "electrico"),
        "Camión minero": ("CAMION", cfg["equipos"]["camión_minero"], "diesel"),
        "Locomotora": ("LOCO", cfg["equipos"]["locomotora"], "electrico"),
        "Compresora": ("COMP", cfg["equipos"]["compresora"], "electrico"),
        "Bomba": ("BOMBA", cfg["equipos"]["bomba"], "electrico"),
        "Perforadora diamantina": ("PERF", cfg["equipos"]["perforadora_diamantina"], "diesel"),
        "Grúa montacargas": ("GRUA", cfg["equipos"]["grua_montacables"], "diesel"),
        "Horquilla": ("HORQ", cfg["equipos"]["horquilla"], "diesel"),
        "Camión agua": ("AGUA", cfg["equipos"]["camión_agua"], "diesel"),
    }
    unidades: list[tuple[str, str, str, str]] = []
    for tipo, (pref, n, energia) in tipos.items():
        for i in range(1, n + 1):
            unidades.append((f"{pref}-{i:02d}", tipo, energia, f"Modelo {tipo[:3].upper()}-{2018 + (i % 6)}"))
    ccs_mina = dim_cc[dim_cc["area"].isin(["Mina", "Mantenimiento", "Planta"])]["id_cc"].tolist()
    filas: list[dict[str, Any]] = []

    # Registros semanales 2023-2027
    semanas = pd.date_range("2023-01-02", "2027-12-27", freq="W-MON")
    for fecha in semanas:
        anio, mes = fecha.year, fecha.month
        if anio == 2027:
            # 2027 solo planificación: menos registros
            pass
        for id_eq, tipo, energia, modelo in unidades:
            horas_periodo = 168.0
            disponibilidad = float(np.clip(rng.normal(0.88, 0.05), 0.65, 0.99))
            utilizacion = float(np.clip(rng.normal(0.78, 0.07), 0.45, 0.98))
            horas_operativas = horas_periodo * disponibilidad * utilizacion
            horas_parada = horas_periodo - horas_operativas
            horas_mant = horas_parada * float(rng.uniform(0.35, 0.6))
            if mes in cfg["produccion"]["meses_parada_planta"] and tipo in {"Compresora", "Bomba"}:
                horas_mant *= 1.5
            consumo_diesel = horas_operativas * float(rng.uniform(6, 22)) if energia == "diesel" else 0.0
            consumo_energia = horas_operativas * float(rng.uniform(15, 90)) if energia == "electrico" else 0.0
            t_transportadas = horas_operativas * float(rng.uniform(18, 38)) if tipo in {"Scoop LHD", "Camión minero", "Locomotora"} else 0.0
            filas.append({
                "fecha": fecha,
                "anio": anio,
                "mes": mes,
                "periodo": f"{anio}-{mes:02d}",
                "id_equipo": id_eq,
                "tipo_equipo": tipo,
                "modelo": modelo,
                "id_cc": rng.choice(ccs_mina),
                "tipo_registro": "semanal",
                "horas_operativas": round(horas_operativas, 2),
                "horas_parada": round(horas_parada, 2),
                "horas_mantenimiento": round(horas_mant, 2),
                "disponibilidad_mecanica": round(disponibilidad, 4),
                "utilizacion": round(utilizacion, 4),
                "consumo_diesel_l": round(consumo_diesel, 1),
                "consumo_energia_kwh": round(consumo_energia, 1),
                "t_transportadas": round(t_transportadas, 1),
                "estado": "Operativo" if disponibilidad > 0.8 else "En mantenimiento",
            })

    # Detalle diario 2026 para scoops y jumbos (mayor granularidad)
    for fecha in pd.date_range("2026-01-01", "2026-12-31", freq="D"):
        for id_eq, tipo, energia, modelo in [u for u in unidades if u[1] in {"Scoop LHD", "Jumbo"}]:
            disponibilidad = float(np.clip(rng.normal(0.9, 0.04), 0.7, 0.99))
            utilizacion = float(np.clip(rng.normal(0.82, 0.06), 0.5, 0.99))
            horas_operativas = 24 * disponibilidad * utilizacion
            horas_parada = 24 - horas_operativas
            filas.append({
                "fecha": fecha,
                "anio": 2026,
                "mes": fecha.month,
                "periodo": fecha.strftime("%Y-%m"),
                "id_equipo": id_eq,
                "tipo_equipo": tipo,
                "modelo": modelo,
                "id_cc": rng.choice(ccs_mina),
                "tipo_registro": "diario",
                "horas_operativas": round(horas_operativas, 2),
                "horas_parada": round(horas_parada, 2),
                "horas_mantenimiento": round(horas_parada * rng.uniform(0.3, 0.55), 2),
                "disponibilidad_mecanica": round(disponibilidad, 4),
                "utilizacion": round(utilizacion, 4),
                "consumo_diesel_l": round(horas_operativas * rng.uniform(6, 22), 1) if energia == "diesel" else 0.0,
                "consumo_energia_kwh": round(horas_operativas * rng.uniform(20, 80), 1) if energia == "electrico" else 0.0,
                "t_transportadas": round(horas_operativas * rng.uniform(18, 35), 1) if tipo == "Scoop LHD" else 0.0,
                "estado": "Operativo" if disponibilidad > 0.8 else "En mantenimiento",
            })
    return pd.DataFrame(filas)


def generar_valorizacion(dim_contratista: pd.DataFrame, cfg: dict[str, Any], rng: np.random.Generator) -> pd.DataFrame:
    """
    Genera valorizaciones mensuales calibradas al presupuesto de contratistas
    (~US$ 30 M/año). Primero se define un monto mensual por contratista y luego
    se reparte entre sus partidas; el metrado se deriva con un precio unitario
    coherente con la unidad de medida.
    """
    periodos = _periodos(2024, 2027)
    filas: list[dict[str, Any]] = []
    for _, ct in dim_contratista.iterrows():
        partidas = PARTIDAS_CONTRATISTA[ct["especialidad"]]
        for periodo in periodos:
            anio, mes = map(int, periodo.split("-"))
            # Monto mensual del contrato: ~US$ 100k promedio, con variabilidad
            monto_mes = float(rng.lognormal(mean=np.log(100_000), sigma=0.30))
            shares = rng.dirichlet(np.array([2.0, 1.5, 1.5]))
            for (partida, unidad), share in zip(partidas, shares):
                monto_partida = monto_mes * float(share)
                avance = float(np.clip(rng.normal(0.93, 0.13), 0.50, 1.20))
                if unidad in {"servicio", "mes"}:
                    metrado = 1.0
                    precio_unitario = monto_partida
                elif unidad == "persona":
                    precio_unitario = float(rng.uniform(80, 250))
                    metrado = monto_partida / precio_unitario
                elif unidad == "t":
                    precio_unitario = float(rng.uniform(6, 35))
                    metrado = monto_partida / precio_unitario
                elif unidad == "m3":
                    precio_unitario = float(rng.uniform(45, 180))
                    metrado = monto_partida / precio_unitario
                elif unidad == "m2":
                    precio_unitario = float(rng.uniform(25, 90))
                    metrado = monto_partida / precio_unitario
                elif unidad == "m":
                    precio_unitario = float(rng.uniform(35, 140))
                    metrado = monto_partida / precio_unitario
                else:  # un
                    precio_unitario = float(rng.uniform(20, 120))
                    metrado = monto_partida / precio_unitario

                metrado_contractual = metrado * 12 / max(avance, 0.1)
                bruto = metrado * precio_unitario
                adicionales = bruto * float(rng.uniform(0, 0.08)) if rng.random() < 0.3 else 0.0
                penalidad = bruto * cfg["valorizacion"]["penalidad_multa_pct"] if avance < 0.80 else 0.0
                retencion = bruto * cfg["valorizacion"]["retencion_contratista_pct"]
                neto = bruto + adicionales - penalidad - retencion
                filas.append({
                    "periodo": periodo,
                    "anio": anio,
                    "mes": mes,
                    "id_contratista": ct["id_contratista"],
                    "contratista": ct["razon_social"],
                    "especialidad": ct["especialidad"],
                    "partida": partida,
                    "unidad": unidad,
                    "metrado_contractual": round(metrado_contractual, 2),
                    "metrado": round(metrado, 2),
                    "precio_unitario": round(precio_unitario, 2),
                    "monto_bruto": round(bruto, 2),
                    "adicionales": round(adicionales, 2),
                    "avance_pct": round(avance, 4),
                    "penalidades": round(penalidad, 2),
                    "retencion": round(retencion, 2),
                    "monto_neto": round(neto, 2),
                    "estado": "Valorizado" if periodo <= "2026-10" else "Proyectado",
                })
    return pd.DataFrame(filas)


def generar_proyectos(cfg: dict[str, Any], dim_wbs: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    filas: list[dict[str, Any]] = []
    for i, proy in enumerate(cfg["proyectos_inversion"]):
        inicio = pd.Timestamp(proy["inicio"])
        duracion = 12
        retraso = int(proy.get("retraso_meses", 0) or 0)
        capex = float(proy["capex_inicial_usd"])
        ahorro = float(proy["ahorro_anual_usd"])
        vida = int(proy["vida_util_anios"])
        fin = inicio + pd.DateOffset(months=duracion + retraso + vida * 12 - 1)
        periodos = pd.date_range(inicio.replace(day=1), fin.replace(day=1), freq="MS")
        acumulado = 0.0
        for j, fecha in enumerate(periodos):
            en_implementacion = j < duracion
            if en_implementacion:
                capex_mes = capex / duracion * (1 + retraso * 0.04)
            elif j == duracion + retraso:
                capex_mes = capex * 0.02  # contingencias / cierre (solo una vez)
            else:
                capex_mes = 0.0
            ahorro_mes = ahorro / 12 if j >= duracion + retraso else 0.0
            opex_mes = ahorro_mes * 0.05 if ahorro_mes else 0.0
            flujo = ahorro_mes - opex_mes - capex_mes
            acumulado += flujo
            filas.append({
                "id_proyecto": f"PRY-{i + 1:02d}",
                "proyecto": proy["nombre"],
                "tipo": proy["tipo"],
                "periodo": fecha.strftime("%Y-%m"),
                "anio": fecha.year,
                "mes": fecha.month,
                "fase": "Implementación" if en_implementacion else ("Operación" if ahorro_mes > 0 else "Cierre"),
                "capex_usd": round(capex_mes, 2),
                "ahorro_usd": round(ahorro_mes, 2),
                "opex_usd": round(opex_mes, 2),
                "flujo_neto_usd": round(flujo, 2),
                "flujo_acumulado_usd": round(acumulado, 2),
                "vida_util_anios": vida,
            })
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# VALIDACIÓN
# ---------------------------------------------------------------------------
def validar_datos(tablas: dict[str, pd.DataFrame], cfg: dict[str, Any]) -> dict[str, Any]:
    """Ejecuta controles básicos de calidad y devuelve un reporte estructurado."""
    reporte: dict[str, Any] = {"checks": [], "ok": True}
    requeridos = {
        "fact_real_diario": ["id_transaccion", "fecha", "id_cc", "id_elemento", "monto_usd"],
        "fact_presupuesto_mensual": ["anio", "mes", "id_cc", "id_elemento", "monto_presupuesto_inicial", "version"],
        "fact_produccion_mensual": ["periodo", "t_tratadas", "ley_au_g_pt", "rec_au", "au_eq_oz"],
        "fact_movimientos_presupuesto": ["id_movimiento", "tipo", "monto", "estado"],
        "fact_valorizacion_contratista": ["periodo", "id_contratista", "monto_bruto", "monto_neto"],
    }

    def check(nombre: str, condicion: bool, detalle: str = "") -> None:
        reporte["checks"].append({"check": nombre, "ok": bool(condicion), "detalle": detalle})
        reporte["ok"] = reporte["ok"] and bool(condicion)

    for tabla, cols in requeridos.items():
        df = tablas[tabla]
        for col in cols:
            check(f"{tabla}.{col} sin nulos críticos", df[col].notna().all(), f"nulos={int(df[col].isna().sum())}")
        check(f"{tabla} tiene filas", len(df) > 0, f"filas={len(df)}")

    real = tablas["fact_real_diario"]
    check("real: montos positivos", bool((real["monto_usd"] > 0).all()), f"min={real['monto_usd'].min():.2f}")
    check("real: fechas en rango 2023-2027", bool(real["fecha"].between("2023-01-01", "2027-12-31").all()))
    check("real: sin transacciones duplicadas", not real["id_transaccion"].duplicated().any())
    check("real: PEN coherente con USD", bool((real["monto_pen"] > 0).all()))

    prod = tablas["fact_produccion_mensual"]
    check("producción: leyes Au en rango", bool(prod["ley_au_g_pt"].between(0.5, 8).all()))
    check("producción: recuperaciones en [0,1]", bool(prod["rec_au"].between(0, 1).all()))
    check("producción: toneladas en rango", bool(prod["t_tratadas"].between(1000, 120000).all()))
    check("producción: Au-eq positivo", bool((prod["au_eq_oz"] > 0).all()))

    ppto = tablas["fact_presupuesto_mensual"]
    check("presupuesto: montos positivos", bool((ppto["monto_presupuesto_inicial"] > 0).all()))
    total_ppto = float(ppto["monto_presupuesto_inicial"].sum())
    check("presupuesto: total razonable", 50_000_000 < total_ppto < 1_000_000_000, f"total={total_ppto:,.0f}")

    mov = tablas["fact_movimientos_presupuesto"]
    transferencias = mov[mov["tipo"] == "Transferencia"]
    check("transferencias: tienen origen y destino", bool(transferencias["cc_origen"].notna().all() and transferencias["cc_destino"].notna().all()))
    check("transferencias: no nulas", bool(transferencias["monto"].notna().all()))

    val = tablas["fact_valorizacion_contratista"]
    check("valorización: neto ≤ bruto + adicionales", bool((val["monto_neto"] <= val["monto_bruto"] + val["adicionales"] + 0.01).all()))

    total_filas = sum(len(df) for df in tablas.values())
    check("volumen total ≥ 400,000 filas", total_filas >= 400_000, f"total={total_filas:,}")
    reporte["total_filas"] = total_filas
    return reporte


# ---------------------------------------------------------------------------
# ORQUESTADOR
# ---------------------------------------------------------------------------
def generar_todo(cfg: dict[str, Any] | None = None) -> dict[str, pd.DataFrame]:
    global dim_contratista, dim_proveedor, dim_material
    if cfg is None:
        cfg = cargar_config()
    asegurar_directorios()
    rng = semilla_rng(int(cfg["semilla"]))
    LOG.info("Generando dimensiones...")
    dim_fecha = crear_dim_fecha(cfg)
    dim_cc = crear_dim_centro_costo()
    dim_elemento = crear_dim_elemento_costo()
    dim_wbs = crear_dim_wbs(cfg)
    dim_contratista = crear_dim_contratista(rng)
    dim_proveedor = crear_dim_proveedor(rng)
    dim_material = crear_dim_material(rng)

    LOG.info("Generando producción...")
    prod_mensual = generar_produccion_mensual(cfg, rng)
    prod_diaria = generar_produccion_diaria(cfg, rng)

    LOG.info("Construyendo catálogo de combinaciones CC-elemento...")
    combos = construir_combos(dim_cc, dim_elemento, dim_wbs, cfg, rng)
    LOG.info("Generando presupuesto (%s combinaciones)...", len(combos))
    ppto = generar_presupuesto(combos, prod_mensual, cfg, rng)

    LOG.info("Generando real diario (esto puede tardar unos segundos)...")
    real_diario, real_mensual = generar_real(combos, ppto, dim_cc, dim_elemento, dim_wbs, prod_mensual, cfg, rng)

    LOG.info("Generando forecast baseline, movimientos, RRHH, equipos, contratistas y proyectos...")
    forecast = generar_forecast_baseline(combos, ppto, real_mensual, cfg, rng)
    movimientos = generar_movimientos(combos, cfg, rng)
    rrhh = generar_rrhh(cfg, dim_cc, rng)
    equipos = generar_equipos(cfg, dim_cc, rng)
    valorizacion = generar_valorizacion(dim_contratista, cfg, rng)
    proyectos = generar_proyectos(cfg, dim_wbs, rng)

    tablas = {
        "dim_fecha": dim_fecha,
        "dim_centro_costo": dim_cc,
        "dim_elemento_costo": dim_elemento,
        "dim_wbs_proyecto": dim_wbs,
        "dim_contratista": dim_contratista,
        "dim_proveedor": dim_proveedor,
        "dim_material": dim_material,
        "fact_real_diario": real_diario,
        "fact_presupuesto_mensual": ppto,
        "fact_movimientos_presupuesto": movimientos,
        "fact_forecast_mensual": forecast,
        "fact_produccion_mensual": prod_mensual,
        "fact_produccion_diaria": prod_diaria,
        "fact_rrhh_hh": rrhh,
        "fact_equipos": equipos,
        "fact_valorizacion_contratista": valorizacion,
        "fact_proyectos_inversion": proyectos,
    }
    LOG.info("Validando datos...")
    reporte = validar_datos(tablas, cfg)
    tablas["_validacion"] = pd.DataFrame(reporte["checks"])  # type: ignore[assignment]
    return tablas


def guardar_tablas(tablas: dict[str, pd.DataFrame], cfg: dict[str, Any]) -> dict[str, Any]:
    resumen: dict[str, Any] = {
        "unidad_minera": cfg["unidad_minera"]["nombre"],
        "semilla": cfg["semilla"],
        "tablas": {},
    }
    for nombre, df in tablas.items():
        if nombre.startswith("_"):
            continue
        ruta = guardar_parquet(df, nombre, RUTA_RAW)
        guardar_muestra_csv(df, nombre, n=5000)
        info: dict[str, Any] = {"filas": int(len(df)), "columnas": int(df.shape[1]), "ruta": str(ruta)}
        for col in ("fecha", "periodo", "periodo_fiscal"):
            if col in df.columns:
                info[f"{col}_min"] = str(df[col].min())
                info[f"{col}_max"] = str(df[col].max())
                break
        for col in ("monto_usd", "monto_presupuesto_inicial", "monto", "t_tratadas"):
            if col in df.columns:
                info[f"total_{col}"] = round(float(df[col].sum()), 2)
        resumen["tablas"][nombre] = info
        LOG.info("  %-32s %10s filas", nombre, f"{len(df):,}")
    resumen["validacion"] = tablas["_validacion"].to_dict(orient="records")
    resumen["total_filas"] = int(sum(v["filas"] for v in resumen["tablas"].values()))
    with open(RUTA_RAW / "resumen_generacion.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2, default=str)
    LOG.info("Total de filas generadas: %s", f"{resumen['total_filas']:,}")
    return resumen


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera los datos sintéticos de UM-ANDINA")
    parser.add_argument("--config", type=str, default=None, help="Ruta alternativa al YAML de parámetros")
    args = parser.parse_args()
    cfg = cargar_config(args.config) if args.config else cargar_config()
    tablas = generar_todo(cfg)
    resumen = guardar_tablas(tablas, cfg)
    print(json.dumps({"total_filas": resumen["total_filas"], "validacion_ok": all(c["ok"] for c in resumen["validacion"])}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
