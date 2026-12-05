# -*- coding: utf-8 -*-
"""
run_all.py – Orquestador end-to-end del proyecto UM-ANDINA
==========================================================
Ejecuta las fases en el orden correcto y detiene el pipeline si alguna falla.

Uso:
    python run_all.py                     # pipeline completo + reportes
    python run_all.py --con-tests         # además ejecuta pytest
    python run_all.py --sin-reportes      # omite Excel/PowerPoint (más rápido)
    python run_all.py --anio 2026 --mes 10
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


def ejecutar(nombre: str, comando: list[str]) -> None:
    """Ejecuta un paso mostrando su duración y aborta si retorna error."""
    print(f"\n{'=' * 78}\n▶ {nombre}\n{'=' * 78}", flush=True)
    inicio = time.perf_counter()
    resultado = subprocess.run(comando, cwd=RAIZ)
    duracion = time.perf_counter() - inicio
    if resultado.returncode != 0:
        print(f"✖ Falló '{nombre}' (código {resultado.returncode}) tras {duracion:.1f} s.")
        raise SystemExit(resultado.returncode)
    print(f"✔ {nombre} completado en {duracion:.1f} s.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline completo de control de costos mineros")
    parser.add_argument("--anio", type=int, default=2026, help="Año de corte para control y reportes")
    parser.add_argument("--mes", type=int, default=10, help="Mes de corte (1-12)")
    parser.add_argument("--sin-reportes", action="store_true", help="Omite la generación de Excel/PowerPoint")
    parser.add_argument("--con-tests", action="store_true", help="Ejecuta pytest al final")
    args = parser.parse_args()

    py = sys.executable
    pasos: list[tuple[str, list[str]]] = [
        ("Fase 1 · Generación de datos sintéticos", [py, "-m", "src.generar_datos"]),
        ("Fase 2 · Modelo dimensional, cubo y DuckDB", [py, "-m", "src.modelo_datos"]),
        ("Fase 3 · Formulación presupuesto 2027", [py, "-m", "src.presupuesto", "--anio", "2027"]),
        (
            "Fase 3b · Reporte Presupuesto vs Real 2026-10",
            [py, "-m", "src.presupuesto", "--anio", str(args.anio), "--mes", str(args.mes), "--reporte"],
        ),
        ("Fase 4 · Forecast, backtesting y cierre", [py, "-m", "src.forecast"]),
        (
            "Fase 5 · Control de costos y productividad",
            [py, "-m", "src.control_costos", "--anio", str(args.anio), "--mes", str(args.mes)],
        ),
        ("Fase 6 · Valorización de contratistas", [py, "-m", "src.contratistas"]),
        ("Fase 7 · Evaluación económica de proyectos", [py, "-m", "src.evaluacion_economica"]),
    ]
    if not args.sin_reportes:
        pasos.append(
            (
                "Fase 9 · Reportes Excel y PowerPoint",
                [py, "-m", "src.reportes", "--mes", f"{args.anio}-{args.mes:02d}"],
            )
        )

    inicio = time.perf_counter()
    for nombre, comando in pasos:
        ejecutar(nombre, comando)

    if args.con_tests:
        ejecutar("Tests automatizados (pytest)", [py, "-m", "pytest", "-q"])

    total = time.perf_counter() - inicio
    print(f"\n{'=' * 78}")
    print(f"✅ Pipeline completado en {total:.1f} s")
    print("   Dashboard:  streamlit run app/Home.py")
    print("   Notebook:   jupyter lab notebooks/01_EDA_y_validacion.ipynb")
    print(f"   Reportes:   data/exports/reporte_costos_{args.anio}_{args.mes:02d}.xlsx")
    print(f"               data/exports/comite_costos_{args.anio}_{args.mes:02d}.pptx")
    print(f"{'=' * 78}")


if __name__ == "__main__":
    main()
