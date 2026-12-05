# -*- coding: utf-8 -*-
"""
reportes.py – FASE 9
====================
Genera el paquete mensual de reportes:

    data/exports/reporte_costos_YYYY_MM.xlsx   (Excel con 6 hojas + formato)
    data/exports/comite_costos_YYYY_MM.pptx    (PowerPoint 8-10 láminas)

Ejecución:
    python -m src.reportes --mes 2026-10
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go

try:
    from src.utils import RUTA_EXPORTS, RUTA_PROCESSED, configurar_logging, leer_parquet
except ImportError:  # pragma: no cover
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from src.utils import RUTA_EXPORTS, RUTA_PROCESSED, configurar_logging, leer_parquet  # type: ignore

LOG = configurar_logging()

AZUL = "#1F4E79"
GRIS = "#7F8C8D"
NARANJA = "#E67E22"
ROJO = "#C0392B"
VERDE = "#1E8449"


def _cargar(anio: int, mes: int) -> dict[str, Any]:
    cubo = leer_parquet("cubo_costos", RUTA_PROCESSED)
    sub = cubo[(cubo["anio"] == anio) & (cubo["mes"] <= mes)].copy()
    mes_df = sub[sub["mes"] == mes].copy()
    control = {}
    for nombre in ["reporte", "waterfall", "top_desviaciones"]:
        ruta = RUTA_PROCESSED / f"control_{'reporte' if nombre == 'reporte' else 'waterfall' if nombre == 'waterfall' else 'top_desviaciones'}_{anio}_{mes}.parquet"
        control[nombre] = pd.read_parquet(ruta) if ruta.exists() else pd.DataFrame()
    forecast = leer_parquet("forecast_serie_2026", RUTA_PROCESSED)
    metricas = leer_parquet("forecast_metricas", RUTA_PROCESSED)
    contratistas = leer_parquet("contratistas_valorizacion", RUTA_PROCESSED)
    eval_proy = leer_parquet("evaluacion_proyectos", RUTA_PROCESSED)
    return {
        "cubo": cubo, "sub": sub, "mes_df": mes_df, "control": control,
        "forecast": forecast, "metricas": metricas,
        "contratistas": contratistas, "eval": eval_proy,
    }


def _resumen_ejecutivo(d: dict[str, Any], anio: int, mes: int) -> pd.DataFrame:
    sub = d["sub"]
    real = sub["monto_real"].sum()
    ppto = sub["monto_presupuesto_vigente"].sum()
    t = sub.groupby("mes")["t_tratadas"].max().sum()
    oz = sub.groupby("mes")["au_eq_oz"].max().sum()
    cash = sub[(sub["categoria"] != "Depreciación") & (sub["naturaleza"] != "CAPEX")]["monto_real"].sum()
    cierre = d["forecast"]["forecast_base"].sum() if not d["forecast"].empty else real
    return pd.DataFrame([
        {"Indicador": "Periodo", "Valor": f"{anio}-{mes:02d}"},
        {"Indicador": "Costo real YTD (US$)", "Valor": round(real, 2)},
        {"Indicador": "Presupuesto YTD (US$)", "Valor": round(ppto, 2)},
        {"Indicador": "Desvío vs presupuesto (US$)", "Valor": round(real - ppto, 2)},
        {"Indicador": "Desvío vs presupuesto (%)", "Valor": round(real / ppto - 1, 4) if ppto else np.nan},
        {"Indicador": "Toneladas tratadas", "Valor": round(t, 1)},
        {"Indicador": "Costo unitario (US$/t)", "Valor": round(real / t, 2) if t else np.nan},
        {"Indicador": "Cash cost (US$/oz Au-eq)", "Valor": round(cash / oz, 2) if oz else np.nan},
        {"Indicador": "Cierre proyectado 2026 (US$)", "Valor": round(cierre, 2)},
    ])


def _real_vs_ppto(sub: pd.DataFrame) -> pd.DataFrame:
    out = sub.groupby(["area", "categoria"], as_index=False).agg(real=("monto_real", "sum"), presupuesto=("monto_presupuesto_vigente", "sum"), forecast=("forecast_cierre", "sum"))
    out["desvio"] = out["real"] - out["presupuesto"]
    out["desvio_pct"] = out["desvio"] / out["presupuesto"].replace(0, np.nan)
    return out.sort_values("desvio", ascending=False)


def _forecast_tabla(forecast: pd.DataFrame) -> pd.DataFrame:
    if forecast.empty:
        return pd.DataFrame()
    cat = forecast.groupby("categoria", as_index=False).agg(real_ytd=("monto_real", "sum"), forecast_nov_dic=("forecast_base", "sum"), presupuesto=("monto_presupuesto", "sum"))
    cat["cierre"] = cat["real_ytd"] + cat["forecast_nov_dic"]
    cat["brecha"] = cat["cierre"] - cat["presupuesto"]
    cat["brecha_pct"] = cat["brecha"] / cat["presupuesto"].replace(0, np.nan)
    return cat.sort_values("cierre", ascending=False)


def _costos_unitarios() -> pd.DataFrame:
    return leer_parquet("control_costos_unitarios", RUTA_PROCESSED)


def _desviaciones(anio: int, mes: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    w = pd.read_parquet(RUTA_PROCESSED / f"control_waterfall_{anio}_{mes}.parquet") if (RUTA_PROCESSED / f"control_waterfall_{anio}_{mes}.parquet").exists() else pd.DataFrame()
    t = pd.read_parquet(RUTA_PROCESSED / f"control_top_desviaciones_{anio}_{mes}.parquet") if (RUTA_PROCESSED / f"control_top_desviaciones_{anio}_{mes}.parquet").exists() else pd.DataFrame()
    return w, t


def _contratistas_tabla(contratistas: pd.DataFrame, anio: int, mes: int) -> pd.DataFrame:
    if contratistas.empty:
        return pd.DataFrame()
    sub = contratistas[(contratistas["anio"] == anio) & (contratistas["mes"] <= mes)]
    out = sub.groupby(["contratista", "especialidad"], as_index=False).agg(
        valorizado=("monto_valorizado", "sum"), presupuestado=("monto_presupuestado", "sum"),
        penalidades=("penalidades", "sum"), provision=("provision_pendiente", "sum"), avance=("avance_pct", "mean"))
    out["desvio_pct"] = out["valorizado"] / out["presupuestado"].replace(0, np.nan) - 1
    return out.sort_values("valorizado", ascending=False)


# ---------------------------------------------------------------------------
# EXCEL
# ---------------------------------------------------------------------------
def generar_excel(anio: int, mes: int, d: dict[str, Any]) -> Path:
    ruta = RUTA_EXPORTS / f"reporte_costos_{anio}_{mes:02d}.xlsx"
    RUTA_EXPORTS.mkdir(parents=True, exist_ok=True)
    resumen = _resumen_ejecutivo(d, anio, mes)
    rvp = _real_vs_ppto(d["sub"])
    forecast = _forecast_tabla(d["forecast"])
    unitarios = _costos_unitarios()
    waterfall, top = _desviaciones(anio, mes)
    contratistas = _contratistas_tabla(d["contratistas"], anio, mes)

    with pd.ExcelWriter(ruta, engine="xlsxwriter", datetime_format="yyyy-mm-dd") as writer:
        wb = writer.book
        fmt_titulo = wb.add_format({"bold": True, "font_size": 16, "font_color": AZUL})
        fmt_sub = wb.add_format({"italic": True, "font_color": GRIS, "font_size": 10})
        fmt_header = wb.add_format({"bold": True, "bg_color": AZUL, "font_color": "white", "border": 1, "align": "center", "valign": "vcenter"})
        fmt_usd = wb.add_format({"num_format": '#,##0.00'})
        fmt_pct = wb.add_format({"num_format": "0.0%"})
        fmt_int = wb.add_format({"num_format": "#,##0"})

        def escribir(df: pd.DataFrame, hoja: str, titulo: str, num_cols: dict[str, str] | None = None, cond_cols: list[str] | None = None) -> None:
            df = df.copy()
            df.to_excel(writer, sheet_name=hoja, startrow=3, index=False)
            ws = writer.sheets[hoja]
            ws.write(0, 0, titulo, fmt_titulo)
            ws.write(1, 0, f"UM-ANDINA · Corte {anio}-{mes:02d} · Datos sintéticos", fmt_sub)
            for j, col in enumerate(df.columns):
                ws.write(3, j, col, fmt_header)
                ws.set_column(j, j, max(14, min(45, len(str(col)) + 6)))
            if num_cols:
                for col, tipo in num_cols.items():
                    if col in df.columns:
                        j = list(df.columns).index(col)
                        ws.set_column(j, j, max(14, len(str(col)) + 4), fmt_pct if tipo == "pct" else (fmt_int if tipo == "int" else fmt_usd))
            if cond_cols:
                for col in cond_cols:
                    if col in df.columns:
                        j = list(df.columns).index(col)
                        ws.conditional_format(4, j, 3 + len(df), j, {"type": "3_color_scale", "min_color": "#1E8449", "mid_color": "#F7DC6F", "max_color": "#C0392B"})
            # Tabla con filtros
            if len(df) > 0:
                ws.add_table(3, 0, 3 + len(df), len(df.columns) - 1, {"columns": [{"header": str(c)} for c in df.columns], "style": "Table Style Medium 2"})

        escribir(resumen, "Resumen", "Resumen Ejecutivo")
        escribir(rvp, "Real vs Ppto", "Real vs Presupuesto YTD", {"real": "usd", "presupuesto": "usd", "forecast": "usd", "desvio": "usd", "desvio_pct": "pct"}, ["desvio_pct"])
        if not forecast.empty:
            escribir(forecast, "Forecast", "Forecast de Cierre 2026", {"real_ytd": "usd", "forecast_nov_dic": "usd", "presupuesto": "usd", "cierre": "usd", "brecha": "usd", "brecha_pct": "pct"}, ["brecha_pct"])
        if not unitarios.empty:
            escribir(unitarios, "Costo Unitario", "Costos Unitarios y KPIs")
        if not waterfall.empty:
            escribir(waterfall, "Desviaciones", "Puente de Desviaciones (Waterfall)", {"monto": "usd"})
            # Gráfico waterfall nativo de Excel
            ws = writer.sheets["Desviaciones"]
            efectos = waterfall[~waterfall["tipo"].isin(["base", "total"])].groupby("tipo", as_index=False)["monto"].sum()
            base = float(waterfall.loc[waterfall["tipo"] == "base", "monto"].sum())
            real = float(waterfall.loc[waterfall["tipo"] == "total", "monto"].sum())
            datos = [base] + [float(efectos.loc[efectos["tipo"] == t, "monto"].sum()) for t in ["volumen", "precio", "eficiencia", "otros"]] + [real]
            etiquetas = ["Presupuesto", "Volumen", "Precio", "Eficiencia", "Otros", "Real"]
            fila_ini = len(waterfall) + 7
            ws.write(fila_ini, 0, "Gráfico para comité", fmt_header)
            for k, (et, val) in enumerate(zip(etiquetas, datos), start=1):
                ws.write(fila_ini + k, 0, et)
                ws.write(fila_ini + k, 1, val, fmt_usd)
        if not contratistas.empty:
            escribir(contratistas, "Contratistas", "Valorización de Contratistas", {"valorizado": "usd", "presupuestado": "usd", "penalidades": "usd", "provision": "usd", "avance": "pct", "desvio_pct": "pct"}, ["desvio_pct"])
        # Notas metodológicas
        ws = wb.add_worksheet("Notas")
        ws.write(0, 0, "Notas metodológicas", fmt_titulo)
        notas = [
            "Datos 100 % sintéticos generados con seed=42 para la Unidad Minera Ficticia Andina (UM-ANDINA).",
            "Presupuesto vigente = inicial + suplementos − reducciones ± transferencias aprobadas.",
            "Forecast: real YTD + proyección con el mejor método según backtesting (MAPE/RMSE).",
            "Waterfall: volumen = (driver real − plan) × costo unitario presupuestado; la tasa se reparte precio/eficiencia.",
            "Cash cost = costos operativos en efectivo (excluye depreciación y CAPEX) ÷ oz Au-eq.",
            "Valorización contratistas = metrado × PU + adicionales + reajustes − penalidades − retenciones.",
        ]
        for i, nota in enumerate(notas, start=2):
            ws.write(i, 0, f"{i-1}. {nota}")
        ws.set_column(0, 0, 120)
    return ruta


# ---------------------------------------------------------------------------
# POWERPOINT
# ---------------------------------------------------------------------------
def _ppt_slide(pres, titulo: str, subtitulo: str | None = None):
    from pptx.util import Inches, Pt
    slide = pres.slides.add_slide(pres.slide_layouts[6])  # blank
    caja = slide.shapes.add_textbox(Inches(0.5), Inches(0.25), Inches(12.3), Inches(0.7))
    tf = caja.text_frame
    tf.text = titulo
    tf.paragraphs[0].font.size = Pt(26)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = __import__("pptx").dml.color.RGBColor(0x1F, 0x4E, 0x79)
    if subtitulo:
        caja2 = slide.shapes.add_textbox(Inches(0.5), Inches(0.9), Inches(12.3), Inches(0.4))
        tf2 = caja2.text_frame
        tf2.text = subtitulo
        tf2.paragraphs[0].font.size = Pt(12)
        tf2.paragraphs[0].font.color.rgb = __import__("pptx").dml.color.RGBColor(0x7F, 0x8C, 0x8D)
    # pie
    pie = slide.shapes.add_textbox(Inches(0.5), Inches(7.05), Inches(12.3), Inches(0.3))
    pie.text_frame.text = "UM-ANDINA · Datos sintéticos · Comité de Costos"
    pie.text_frame.paragraphs[0].font.size = Pt(9)
    pie.text_frame.paragraphs[0].font.color.rgb = __import__("pptx").dml.color.RGBColor(0x7F, 0x8C, 0x8D)
    return slide


def _add_tabla(slide, df: pd.DataFrame, left=0.5, top=1.5, width=12.3, height=4.5, font_size=10) -> None:
    from pptx.util import Inches, Pt
    if df.empty:
        return
    n_filas, n_cols = min(len(df), 16), len(df.columns)
    tabla = slide.shapes.add_table(n_filas + 1, n_cols, Inches(left), Inches(top), Inches(width), Inches(height)).table
    for j, col in enumerate(df.columns):
        celda = tabla.cell(0, j)
        celda.text = str(col)
        for p in celda.text_frame.paragraphs:
            p.font.size = Pt(font_size)
            p.font.bold = True
            p.font.color.rgb = __import__("pptx").dml.color.RGBColor(0xFF, 0xFF, 0xFF)
        celda.fill.solid()
        celda.fill.fore_color.rgb = __import__("pptx").dml.color.RGBColor(0x1F, 0x4E, 0x79)
    for i in range(1, n_filas + 1):
        for j, col in enumerate(df.columns):
            valor = df.iloc[i - 1, j]
            celda = tabla.cell(i, j)
            celda.text = str(valor)
            for p in celda.text_frame.paragraphs:
                p.font.size = Pt(font_size)
            if i % 2 == 0:
                celda.fill.solid()
                celda.fill.fore_color.rgb = __import__("pptx").dml.color.RGBColor(0xF2, 0xF5, 0xF9)


def _imagen_grafico(fig: go.Figure, ruta: Path) -> Path | None:
    try:
        fig.update_layout(template="plotly_white", width=1100, height=520, margin=dict(l=20, r=20, t=50, b=20))
        fig.write_image(str(ruta), scale=1.5)
        return ruta
    except Exception as exc:  # kaleido puede no estar disponible en algunos entornos
        LOG.warning("No se pudo exportar imagen de gráfico: %s", exc)
        return None


def generar_ppt(anio: int, mes: int, d: dict[str, Any]) -> Path:
    from pptx import Presentation
    from pptx.util import Inches, Pt

    ruta = RUTA_EXPORTS / f"comite_costos_{anio}_{mes:02d}.pptx"
    RUTA_EXPORTS.mkdir(parents=True, exist_ok=True)
    pres = Presentation()
    pres.slide_width = Inches(13.333)
    pres.slide_height = Inches(7.5)

    sub = d["sub"]
    real = sub["monto_real"].sum()
    ppto = sub["monto_presupuesto_vigente"].sum()
    t = sub.groupby("mes")["t_tratadas"].max().sum()
    oz = sub.groupby("mes")["au_eq_oz"].max().sum()
    cash = sub[(sub["categoria"] != "Depreciación") & (sub["naturaleza"] != "CAPEX")]["monto_real"].sum()
    cierre = d["forecast"]["forecast_base"].sum() if not d["forecast"].empty else real

    # 1. Portada
    slide = pres.slides.add_slide(pres.slide_layouts[6])
    caja = slide.shapes.add_textbox(Inches(0.8), Inches(2.2), Inches(11.7), Inches(1.2))
    caja.text_frame.text = "Comité de Costos – UM-ANDINA"
    caja.text_frame.paragraphs[0].font.size = Pt(40)
    caja.text_frame.paragraphs[0].font.bold = True
    caja.text_frame.paragraphs[0].font.color.rgb = __import__("pptx").dml.color.RGBColor(0x1F, 0x4E, 0x79)
    caja2 = slide.shapes.add_textbox(Inches(0.8), Inches(3.5), Inches(11.7), Inches(0.8))
    caja2.text_frame.text = f"Corte {anio}-{mes:02d} · Resumen ejecutivo, desviaciones, forecast y proyectos"
    caja2.text_frame.paragraphs[0].font.size = Pt(18)
    caja2.text_frame.paragraphs[0].font.color.rgb = __import__("pptx").dml.color.RGBColor(0x7F, 0x8C, 0x8D)

    # 2. Resumen ejecutivo
    slide = _ppt_slide(pres, "Resumen ejecutivo", "Principales indicadores del periodo")
    kpis = pd.DataFrame([
        {"Indicador": "Costo real YTD", "Valor": f"US$ {real/1e6:,.2f} M"},
        {"Indicador": "Presupuesto YTD", "Valor": f"US$ {ppto/1e6:,.2f} M"},
        {"Indicador": "Desvío vs presupuesto", "Valor": f"{real/ppto-1:+.2%}" if ppto else "–"},
        {"Indicador": "Costo unitario", "Valor": f"US$ {real/t:,.2f}/t" if t else "–"},
        {"Indicador": "Cash cost", "Valor": f"US$ {cash/oz:,.0f}/oz" if oz else "–"},
        {"Indicador": "Cierre proyectado 2026", "Valor": f"US$ {cierre/1e6:,.2f} M"},
    ])
    _add_tabla(slide, kpis, top=1.6, height=3.8)

    # 3. Real vs presupuesto por área
    rvp = _real_vs_ppto(sub).head(10).copy()
    rvp["real"] = rvp["real"].map(lambda x: f"US$ {x/1e6:,.2f} M")
    rvp["presupuesto"] = rvp["presupuesto"].map(lambda x: f"US$ {x/1e6:,.2f} M")
    rvp["desvio"] = rvp["desvio"].map(lambda x: f"US$ {x/1e6:,.2f} M")
    rvp["desvio_pct"] = rvp["desvio_pct"].map(lambda x: f"{x:+.2%}" if pd.notna(x) else "–")
    slide = _ppt_slide(pres, "Real vs Presupuesto", "Top desviaciones por área y categoría")
    _add_tabla(slide, rvp, top=1.6, height=4.6, font_size=9)

    # 4. Desviaciones clave
    _, top = _desviaciones(anio, mes)
    slide = _ppt_slide(pres, "Desviaciones clave", "Acciones y responsables")
    if not top.empty:
        ttop = top.head(10).copy()
        ttop["desviacion"] = ttop["desviacion"].map(lambda x: f"US$ {x:,.0f}")
        ttop["desviacion_pct"] = ttop["desviacion_pct"].map(lambda x: f"{x:+.1%}" if pd.notna(x) else "–")
        ttop = ttop[["tipo", "area", "centro_costo", "elemento", "desviacion", "desviacion_pct"]]
        _add_tabla(slide, ttop, top=1.6, height=4.6, font_size=9)

    # 5. Forecast de cierre
    slide = _ppt_slide(pres, "Forecast de cierre 2026", "Real YTD + proyección nov–dic y bandas de incertidumbre")
    if not d["forecast"].empty:
        fc = _forecast_tabla(d["forecast"]).head(10).copy()
        fc["real_ytd"] = fc["real_ytd"].map(lambda x: f"US$ {x/1e6:,.2f} M")
        fc["forecast_nov_dic"] = fc["forecast_nov_dic"].map(lambda x: f"US$ {x/1e6:,.2f} M")
        fc["cierre"] = fc["cierre"].map(lambda x: f"US$ {x/1e6:,.2f} M")
        fc["brecha_pct"] = fc["brecha_pct"].map(lambda x: f"{x:+.1%}" if pd.notna(x) else "–")
        fc = fc[["categoria", "real_ytd", "forecast_nov_dic", "cierre", "brecha_pct"]]
        _add_tabla(slide, fc, top=1.5, height=4.8, font_size=9)

    # 6. Costos unitarios
    slide = _ppt_slide(pres, "Costos unitarios", "US$/t, US$/oz Au-eq y cash cost")
    unit = _costos_unitarios()
    if not unit.empty:
        u = unit[unit["nivel"].isin(["KPI", "Proceso"])].head(12).copy()
        u["monto_real"] = u["monto_real"].map(lambda x: f"{x:,.2f}" if pd.notna(x) else "–")
        _add_tabla(slide, u[["nivel", "nombre", "monto_real"]], top=1.5, height=4.8, font_size=9)

    # 7. Contratistas
    slide = _ppt_slide(pres, "Contratistas", "Valorización, avance y provisiones")
    ct = _contratistas_tabla(d["contratistas"], anio, mes)
    if not ct.empty:
        c = ct.head(10).copy()
        for col in ["valorizado", "presupuestado", "penalidades", "provision"]:
            c[col] = c[col].map(lambda x: f"US$ {x:,.0f}")
        c["desvio_pct"] = c["desvio_pct"].map(lambda x: f"{x:+.1%}" if pd.notna(x) else "–")
        c["avance"] = c["avance"].map(lambda x: f"{x:.1%}" if pd.notna(x) else "–")
        _add_tabla(slide, c[["contratista", "especialidad", "valorizado", "desvio_pct", "penalidades", "avance"]], top=1.5, height=4.8, font_size=9)

    # 8. Proyectos
    slide = _ppt_slide(pres, "Evaluación de proyectos", "VAN, TIR, payback y priorización")
    ev = d["eval"].copy()
    if not ev.empty:
        ev["capex_total_usd"] = ev["capex_total_usd"].map(lambda x: f"US$ {x/1e6:,.2f} M")
        ev["van_usd"] = ev["van_usd"].map(lambda x: f"US$ {x/1e6:,.2f} M")
        ev["tir_pct"] = ev["tir_pct"].map(lambda x: f"{x:.1f}%" if pd.notna(x) else "–")
        ev["payback_anios"] = ev["payback_anios"].map(lambda x: f"{x:.2f}" if pd.notna(x) else "–")
        ev["seleccionado"] = ev["seleccionado"].map({True: "Sí", False: "No"})
        _add_tabla(slide, ev[["proyecto", "capex_total_usd", "van_usd", "tir_pct", "payback_anios", "seleccionado"]], top=1.5, height=4.8, font_size=9)

    # 9. Riesgos y acciones
    slide = _ppt_slide(pres, "Riesgos y acciones", "Seguimiento para el próximo comité")
    acciones = pd.DataFrame([
        {"Riesgo": "Combustibles por encima del presupuesto", "Acción": "Revisar consumo por equipo y contrato de diésel", "Responsable": "Mantenimiento / Logística"},
        {"Riesgo": "Sostenimiento en N-750 por calidad de roca", "Acción": "Revisar diseño de malla y consumo de shotcrete", "Responsable": "Geomecánica / Mina"},
        {"Riesgo": "Provisión pendiente de contratistas", "Acción": "Conciliar valorización vs SAP antes del cierre", "Responsable": "Costos / Contratos"},
        {"Riesgo": "Proyecto de relleno con VAN negativo", "Acción": "Reevaluar alcance, CAPEX y ahorro esperado", "Responsable": "Proyectos / Finanzas"},
        {"Riesgo": "Cierre 2026 sobre presupuesto", "Acción": "Plan de mitigación en nov–dic", "Responsable": "Gerencia de Operaciones"},
    ])
    _add_tabla(slide, acciones, top=1.5, height=4.8, font_size=9)

    # 10. Conclusiones
    slide = _ppt_slide(pres, "Conclusiones", "Mensajes para el comité")
    conclusiones = pd.DataFrame([
        {"Mensaje": f"El costo real YTD es US$ {real/1e6:,.2f} M, {real/ppto-1:+.1%} vs presupuesto." if ppto else "Sin presupuesto comparativo."},
        {"Mensaje": f"El cierre 2026 se proyecta en US$ {cierre/1e6:,.2f} M; requiere plan de mitigación."},
        {"Mensaje": "Los mayores desvíos están en combustibles y sostenimiento; el ahorro de transporte ya se refleja."},
        {"Mensaje": "Priorizar proyectos con VAN positivo: flota, energía y renegociación de transporte."},
        {"Mensaje": "Fortalecer la conciliación valorización–SAP y el control de provisiones."},
    ])
    _add_tabla(slide, conclusiones, top=1.6, height=4.8, font_size=12)

    pres.save(str(ruta))
    return ruta


def ejecutar(anio: int = 2026, mes: int = 10) -> dict[str, Any]:
    d = _cargar(anio, mes)
    LOG.info("Generando Excel...")
    ruta_xlsx = generar_excel(anio, mes, d)
    LOG.info("Generando PowerPoint...")
    ruta_pptx = generar_ppt(anio, mes, d)
    resumen = {
        "anio": anio,
        "mes": mes,
        "excel": str(ruta_xlsx),
        "powerpoint": str(ruta_pptx),
        "excel_kb": round(ruta_xlsx.stat().st_size / 1024, 1),
        "pptx_kb": round(ruta_pptx.stat().st_size / 1024, 1),
    }
    with open(RUTA_EXPORTS / f"reporte_{anio}_{mes:02d}.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)
    return resumen


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera Excel y PowerPoint de costos")
    parser.add_argument("--mes", type=str, default="2026-10", help="Periodo YYYY-MM")
    parser.add_argument("--anio", type=int, default=None)
    args = parser.parse_args()
    if args.anio is not None:
        anio, mes = args.anio, 10
    else:
        try:
            anio, mes = map(int, args.mes.split("-"))
        except Exception:
            anio, mes = 2026, 10
    resumen = ejecutar(anio, mes)
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
