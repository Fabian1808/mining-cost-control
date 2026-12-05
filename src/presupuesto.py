# -*- coding: utf-8 -*-
"""
presupuesto.py – FASE 3
=======================
Formulación de presupuesto OPEX/CAPEX, presupuesto vigente (inicial +
suplementos ± transferencias − reducciones), validaciones y reporte
Presupuesto vs Real con semáforo.

Ejecución:
    python -m src.presupuesto --anio 2027
    python -m src.presupuesto --reporte --anio 2026 --mes 10
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

try:
    from src.utils import (
        RUTA_PROCESSED,
        asegurar_directorios,
        cargar_config,
        configurar_logging,
        guardar_parquet,
        leer_parquet,
    )
except ImportError:  # pragma: no cover
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from src.utils import (  # type: ignore
        RUTA_PROCESSED,
        asegurar_directorios,
        cargar_config,
        configurar_logging,
        guardar_parquet,
        leer_parquet,
    )

LOG = configurar_logging()


# ---------------------------------------------------------------------------
# Utilidades de presupuesto
# ---------------------------------------------------------------------------
def semaforo_desvio(desvio_pct: float | None, cfg: dict[str, Any]) -> str:
    """Clasifica un desvío porcentual (real/ppto - 1) en verde/ámbar/rojo."""
    if desvio_pct is None or pd.isna(desvio_pct):
        return "Sin datos"
    umbral = cfg["presupuesto"]["umbral_semaforo"]
    if abs(desvio_pct) <= umbral["verde_max"] / 100:
        return "Verde"
    if abs(desvio_pct) <= umbral["ambar_max"] / 100:
        return "Ámbar"
    return "Rojo"


def _pesos_plan(produccion: pd.DataFrame, anio: int, variable: float) -> pd.Series:
    """Devuelve un peso mensual (suma 1) para repartir el presupuesto anual."""
    prod = produccion[produccion["anio"] == anio].copy()
    if prod.empty:
        return pd.Series(1 / 12, index=range(1, 13))
    prod["peso"] = prod["t_tratadas_plan"] / prod["t_tratadas_plan"].sum()
    pesos = prod.set_index("mes")["peso"].reindex(range(1, 13)).fillna(1 / 12)
    pesos = pesos / pesos.sum()
    # mezcla: parte variable sigue producción, parte fija se reparte uniforme
    return pesos * float(variable) + (1 - float(variable)) * (1 / 12)


def formular_presupuesto_anual(anio_objetivo: int = 2027, cfg: dict[str, Any] | None = None) -> pd.DataFrame:
    """
    Formula el presupuesto del año objetivo con la metodología:

        Presupuesto = Base histórica (año anterior)
                    × (driver plan año objetivo / driver año anterior)
                    × inflación
                    × factor de eficiencia

    Se desagrega mensualmente con la curva del plan de producción y separa
    OPEX (CC/elemento) de CAPEX (WBS).
    """
    if cfg is None:
        cfg = cargar_config()
    anio_base = anio_objetivo - 1
    ppto = leer_parquet("fact_presupuesto_mensual")
    produccion = leer_parquet("fact_produccion_mensual")
    dim_cc = leer_parquet("dim_centro_costo")
    dim_el = leer_parquet("dim_elemento_costo")
    dim_wbs = leer_parquet("dim_wbs_proyecto")

    # Base: última versión del año anterior (Revisado si existe)
    versiones = cfg["presupuesto"]["versiones"].get(str(anio_base), ["Aprobado"])
    version_base = "Revisado" if "Revisado" in versiones else versiones[0]
    base = ppto[(ppto["anio"] == anio_base) & (ppto["version"] == version_base)].copy()
    if base.empty:
        base = ppto[ppto["anio"] == anio_base].copy()

    plan_anio = produccion[produccion["anio"] == anio_objetivo]["t_tratadas_plan"].sum()
    plan_base = produccion[produccion["anio"] == anio_base]["t_tratadas_plan"].sum()
    ratio_volumen = float(plan_anio / plan_base) if plan_base else 1.0
    inflacion = 1 + cfg["inflacion"]["anual_servicios_pct"]
    eficiencia = 0.99  # objetivo de eficiencia del año presupuestado

    # Base anual por línea (año anterior)
    anual = (
        base.groupby(["id_cc", "id_elemento", "id_wbs", "naturaleza", "categoria", "tipo_costo"], dropna=False)
        .agg(monto_base=("monto_presupuesto_inicial", "sum"))
        .reset_index()
    )
    # Naturaleza/tipo desde las dimensiones si faltan
    anual = anual.merge(dim_el[["id_elemento", "categoria", "tipo_costo", "naturaleza"]].rename(
        columns={"categoria": "cat_el", "tipo_costo": "tipo_el", "naturaleza": "nat_el"}), on="id_elemento", how="left")
    anual["categoria"] = anual["categoria"].fillna(anual["cat_el"])
    anual["tipo_costo"] = anual["tipo_costo"].fillna(anual["tipo_el"])
    anual["naturaleza"] = anual["naturaleza"].fillna(anual["nat_el"])

    # Factor de volumen: variable = ratio de producción; fijo = 1
    variable = np.where(anual["tipo_costo"] == "Variable", 1.0, 0.25)
    factor_vol = variable * ratio_volumen + (1 - variable)
    factor_naturaleza = np.where(anual["naturaleza"] == "CAPEX", 1.03, 1.0)  # contingencia CAPEX
    anual["monto_anual_objetivo"] = (
        anual["monto_base"] * factor_vol * inflacion * eficiencia * factor_naturaleza
    ).round(2)

    # Apertura mensual
    filas: list[pd.DataFrame] = []
    for _, fila in anual.iterrows():
        var = 1.0 if fila["tipo_costo"] == "Variable" else 0.25
        pesos = _pesos_plan(produccion, anio_objetivo, var)
        for mes, peso in pesos.items():
            filas.append({
                "anio": anio_objetivo,
                "mes": int(mes),
                "periodo": f"{anio_objetivo}-{int(mes):02d}",
                "id_cc": fila["id_cc"],
                "id_elemento": fila["id_elemento"],
                "id_wbs": fila["id_wbs"] if pd.notna(fila["id_wbs"]) else None,
                "naturaleza": fila["naturaleza"],
                "categoria": fila["categoria"],
                "tipo_costo": fila["tipo_costo"],
                "monto_presupuesto": round(float(fila["monto_anual_objetivo"] * peso), 2),
                "version": "Propuesta",
                "metodologia": "Base año anterior × driver plan × inflación × eficiencia",
            })
    ppto_2027 = pd.DataFrame(filas)

    # Enriquecer con nombres
    ppto_2027 = ppto_2027.merge(dim_cc[["id_cc", "nombre", "area"]].rename(columns={"nombre": "centro_costo"}), on="id_cc", how="left")
    ppto_2027 = ppto_2027.merge(dim_el[["id_elemento", "nombre"]].rename(columns={"nombre": "elemento"}), on="id_elemento", how="left")
    ppto_2027 = ppto_2027.merge(dim_wbs[["id_wbs", "nombre_proyecto"]], on="id_wbs", how="left")
    ppto_2027["nombre_proyecto"] = ppto_2027["nombre_proyecto"].fillna("Operación (sin WBS)")
    return ppto_2027


def _efectos_movimientos(movimientos: pd.DataFrame) -> pd.DataFrame:
    """Convierte movimientos aprobados en efectos +monto / -monto por CC-elemento."""
    mov = movimientos[movimientos["estado"] == "Aprobado"].copy()
    filas: list[dict[str, Any]] = []

    def agregar(row: pd.Series, cc: str | None, elemento: str | None, signo: int) -> None:
        if cc is None or elemento is None or pd.isna(cc) or pd.isna(elemento):
            return
        filas.append({
            "anio": int(row["anio"]),
            "id_cc": cc,
            "id_elemento": elemento,
            "tipo": row["tipo"],
            "efecto": round(float(row["monto"]) * signo, 2),
        })

    for _, row in mov.iterrows():
        if row["tipo"] == "Suplemento":
            agregar(row, row["cc_destino"], row["elemento_destino"], +1)
        elif row["tipo"] == "Reducción":
            agregar(row, row["cc_origen"], row["elemento_origen"], -1)
        elif row["tipo"] == "Transferencia":
            agregar(row, row["cc_origen"], row["elemento_origen"], -1)
            agregar(row, row["cc_destino"], row["elemento_destino"], +1)
    return pd.DataFrame(filas)


def calcular_presupuesto_vigente(anio: int, cfg: dict[str, Any] | None = None, con_ejecutado: bool = True) -> pd.DataFrame:
    """
    Calcula el presupuesto vigente anual:

        Vigente = Inicial + Suplementos − Reducciones ± Transferencias

    y valida que las transferencias netas sumen cero. Si `con_ejecutado`, cruza
    con el real del cubo para mostrar el disponible.
    """
    if cfg is None:
        cfg = cargar_config()
    ppto = leer_parquet("fact_presupuesto_mensual")
    movimientos = leer_parquet("fact_movimientos_presupuesto")

    versiones = (
        cfg["presupuesto"]["versiones"].get(str(anio))
        or cfg["presupuesto"]["versiones"].get(anio)
        or ["Aprobado"]
    )
    version = versiones[0] if versiones else "Aprobado"
    # Si ya existe la formulación del año, se usa como presupuesto inicial para
    # que el vigente sea consistente con el archivo formulado (y no con la
    # propuesta cruda de la Fase 1). Si no existe, se cae al hecho presupuestal.
    ruta_formulado = RUTA_PROCESSED / f"presupuesto_{anio}_formulado.parquet"
    if ruta_formulado.exists():
        formulado = pd.read_parquet(ruta_formulado)
        inicial = (
            formulado.groupby(["id_cc", "id_elemento"], dropna=False)
            .agg(presupuesto_inicial=("monto_presupuesto", "sum"))
            .reset_index()
        )
    else:
        inicial = (
            ppto[(ppto["anio"] == anio) & (ppto["version"] == version)]
            .groupby(["id_cc", "id_elemento"], dropna=False)
            .agg(presupuesto_inicial=("monto_presupuesto_inicial", "sum"))
            .reset_index()
        )
    efectos = _efectos_movimientos(movimientos[movimientos["anio"] == anio])
    if not efectos.empty:
        efectos = (
            efectos.groupby(["anio", "id_cc", "id_elemento", "tipo"], as_index=False)["efecto"].sum()
        )
        pivot = efectos.pivot_table(index=["id_cc", "id_elemento"], columns="tipo", values="efecto", aggfunc="sum", fill_value=0.0).reset_index()
    else:
        pivot = pd.DataFrame(columns=["id_cc", "id_elemento", "Suplemento", "Reducción", "Transferencia"])

    out = inicial.merge(pivot, on=["id_cc", "id_elemento"], how="left")
    for col in ["Suplemento", "Reducción", "Transferencia"]:
        if col not in out.columns:
            out[col] = 0.0
        out[col] = out[col].fillna(0.0)
    out["presupuesto_vigente"] = (
        out["presupuesto_inicial"] + out["Suplemento"] + out["Reducción"] + out["Transferencia"]
    ).round(2)

    if con_ejecutado:
        cubo = leer_parquet("cubo_costos", RUTA_PROCESSED)
        real = (
            cubo[cubo["anio"] == anio]
            .groupby(["id_cc", "id_elemento"], dropna=False)
            .agg(ejecutado=("monto_real", "sum"))
            .reset_index()
        )
        out = out.merge(real, on=["id_cc", "id_elemento"], how="left")
        out["ejecutado"] = out["ejecutado"].fillna(0.0)
        out["disponible"] = out["presupuesto_vigente"] - out["ejecutado"]
        out["ejecucion_pct"] = np.where(out["presupuesto_vigente"] != 0, out["ejecutado"] / out["presupuesto_vigente"], np.nan)

    dim_cc = leer_parquet("dim_centro_costo")
    dim_el = leer_parquet("dim_elemento_costo")
    out = out.merge(dim_cc[["id_cc", "nombre", "area"]].rename(columns={"nombre": "centro_costo"}), on="id_cc", how="left")
    out = out.merge(dim_el[["id_elemento", "nombre", "categoria"]].rename(columns={"nombre": "elemento"}), on="id_elemento", how="left")
    out["anio"] = anio
    return out.sort_values(["area", "centro_costo", "elemento"]).reset_index(drop=True)


def validar_movimientos(movimientos: pd.DataFrame) -> dict[str, Any]:
    """Valida integridad del módulo de suplementos y transferencias."""
    checks: list[dict[str, Any]] = []

    def check(nombre: str, ok: bool, detalle: str = "") -> None:
        checks.append({"check": nombre, "ok": bool(ok), "detalle": detalle})

    aprobados = movimientos[movimientos["estado"] == "Aprobado"]
    trans = aprobados[aprobados["tipo"] == "Transferencia"]
    check("Transferencias con origen y destino", bool(trans["cc_origen"].notna().all() and trans["cc_destino"].notna().all()))
    check("Transferencias con monto positivo", bool((trans["monto"] > 0).all()))
    check("Suplementos con destino", bool(aprobados[aprobados["tipo"] == "Suplemento"]["cc_destino"].notna().all()))
    check("Reducciones con origen", bool(aprobados[aprobados["tipo"] == "Reducción"]["cc_origen"].notna().all()))
    check("Montos positivos", bool((movimientos["monto"] > 0).all()))
    check("Estados válidos", set(movimientos["estado"].unique()).issubset({"Aprobado", "Pendiente", "Rechazado"}))
    check("Referencias únicas", not movimientos["id_movimiento"].duplicated().any())

    # Las transferencias no deben cambiar el total global
    efectos = _efectos_movimientos(movimientos)
    if not efectos.empty:
        neto_transferencias = float(efectos[efectos["tipo"] == "Transferencia"]["efecto"].sum())
        check("Transferencias netas = 0", abs(neto_transferencias) < 0.01, f"neto={neto_transferencias:,.2f}")
    else:
        check("Transferencias netas = 0", True, "sin movimientos")

    total_sup = float(aprobados[aprobados["tipo"] == "Suplemento"]["monto"].sum())
    total_red = float(aprobados[aprobados["tipo"] == "Reducción"]["monto"].sum())
    return {
        "ok": all(c["ok"] for c in checks),
        "checks": checks,
        "total_suplementos": total_sup,
        "total_reducciones": total_red,
        "efecto_neto": total_sup - total_red,
    }


def reporte_presupuesto_vs_real(anio: int, mes: int | None = None, cfg: dict[str, Any] | None = None) -> pd.DataFrame:
    """
    Reporte mensual/YTD de Real vs Presupuesto con semáforo.

    Si `mes` es None se usa el año completo; si se indica, se acumula enero-mes.
    """
    if cfg is None:
        cfg = cargar_config()
    cubo = leer_parquet("cubo_costos", RUTA_PROCESSED)
    sub = cubo[cubo["anio"] == anio].copy()
    if mes is not None:
        sub = sub[sub["mes"] <= mes]
    # Solo filas con presupuesto (evita meses sin plan)
    sub = sub[sub["monto_presupuesto_vigente"] != 0]
    reporte = (
        sub.groupby(["area", "categoria"], as_index=False)
        .agg(
            monto_real=("monto_real", "sum"),
            monto_presupuesto=("monto_presupuesto_vigente", "sum"),
            monto_forecast=("forecast_cierre", "sum"),
        )
    )
    reporte["desviacion_abs"] = reporte["monto_real"] - reporte["monto_presupuesto"]
    reporte["desviacion_pct"] = reporte["desviacion_abs"] / reporte["monto_presupuesto"].replace(0, np.nan)
    reporte["ejecucion_pct"] = reporte["monto_real"] / reporte["monto_presupuesto"].replace(0, np.nan)
    reporte["semaforo"] = reporte["desviacion_pct"].map(lambda x: semaforo_desvio(x, cfg))
    reporte["anio"] = anio
    reporte["mes_corte"] = mes
    return reporte.sort_values(["area", "categoria"]).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Presupuesto OPEX/CAPEX, movimientos y control")
    parser.add_argument("--anio", type=int, default=2027)
    parser.add_argument("--mes", type=int, default=None)
    parser.add_argument("--reporte", action="store_true", help="Genera reporte Presupuesto vs Real")
    args = parser.parse_args()
    cfg = cargar_config()
    asegurar_directorios()

    if args.reporte:
        rep = reporte_presupuesto_vs_real(args.anio, args.mes, cfg)
        salida = RUTA_PROCESSED / f"reporte_ppto_vs_real_{args.anio}_{args.mes or 'anual'}.parquet"
        guardar_parquet(rep, salida.stem, RUTA_PROCESSED)
        resumen = {
            "filas": int(len(rep)),
            "monto_real": round(float(rep["monto_real"].sum()), 2),
            "monto_presupuesto": round(float(rep["monto_presupuesto"].sum()), 2),
            "desviacion_pct": round(float(rep["desviacion_abs"].sum() / rep["monto_presupuesto"].sum()), 4),
            "rojos": int((rep["semaforo"] == "Rojo").sum()),
            "ambar": int((rep["semaforo"] == "Ámbar").sum()),
            "verdes": int((rep["semaforo"] == "Verde").sum()),
        }
        print(json.dumps(resumen, ensure_ascii=False, indent=2))
        return

    ppto = formular_presupuesto_anual(args.anio, cfg)
    guardar_parquet(ppto, f"presupuesto_{args.anio}_formulado", RUTA_PROCESSED)
    vigente = calcular_presupuesto_vigente(args.anio, cfg)
    guardar_parquet(vigente, f"presupuesto_vigente_{args.anio}", RUTA_PROCESSED)
    movimientos = leer_parquet("fact_movimientos_presupuesto")
    validacion = validar_movimientos(movimientos)
    with open(RUTA_PROCESSED / f"validacion_movimientos_{args.anio}.json", "w", encoding="utf-8") as f:
        json.dump(validacion, f, ensure_ascii=False, indent=2)
    resumen = {
        "anio": args.anio,
        "filas_presupuesto_formulado": int(len(ppto)),
        "monto_formulado": round(float(ppto["monto_presupuesto"].sum()), 2),
        "opex": round(float(ppto.loc[ppto["naturaleza"] == "OPEX", "monto_presupuesto"].sum()), 2),
        "capex": round(float(ppto.loc[ppto["naturaleza"] == "CAPEX", "monto_presupuesto"].sum()), 2),
        "validacion_movimientos_ok": validacion["ok"],
    }
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
