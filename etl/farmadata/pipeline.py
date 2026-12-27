"""Registro sanitario DIGEMAPS (xlsx) -> CSV limpios + informe de calidad.

Uso: python -m farmadata.pipeline ARCHIVO.xlsx CARPETA_SALIDA
"""
import csv
import datetime as dt
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from python_calamine import CalamineWorkbook

from . import normalizar as n

HOJA = "Registros_Sanitarios"
COLUMNAS = ["Año", "Mes", "Solicitud", "Registro Sanitario", "NombreProducto", "Nombre Generico",
            "Principio Activo", "Fabricante", "Distribuidora", "Representante", "Empaque",
            "Forma Farmaceutica", "Especificacion_envase_primario", "Fecha Expiracion", "Estatus",
            "Tipo de producto"]
MIN_FILAS = 100_000


class ErrorDeCalidad(Exception):
    """El archivo no cumple un criterio GO/NO-GO: no se publica nada."""


def leer(ruta):
    filas = CalamineWorkbook.from_path(str(ruta)).get_sheet_by_name(HOJA).to_python()
    encabezado = [str(c).strip() for c in filas[0][:16]]
    if encabezado != COLUMNAS:
        raise ErrorDeCalidad(f"Cambiaron las columnas de la fuente: {encabezado}")
    return filas[1:]


def fecha(v):
    if isinstance(v, dt.datetime):
        return v.date()
    return v if isinstance(v, dt.date) else None


def transformar(filas):
    medicamentos, rechazos, desplazadas = [], [], 0
    for i, f in enumerate(filas, start=2):  # número de fila en Excel
        if any(n.limpiar(x) for x in f[16:]):
            desplazadas += 1
        if n.plano(f[15]) != "MEDICAMENTOS":
            continue
        nombre, reg_original = n.limpiar(f[4]), n.limpiar(f[3])
        vence = fecha(f[13])
        motivo = None
        if n.plano(f[2]) == "PRUEBA" or "PRUEBA" in (n.plano(reg_original) or "") \
                or "CREADO PARA PRUEB" in (n.plano(nombre) or ""):
            motivo = "registro de prueba del sistema"
        elif not nombre:
            motivo = "sin nombre"
        elif vence is None:
            motivo = "sin fecha de vencimiento"
        if motivo:
            rechazos.append({"fila": i, "motivo": motivo, "registro": reg_original, "nombre": nombre})
            continue
        principio, en_cert = n.principio_activo(f[6])
        anio = int(f[0]) if isinstance(f[0], (int, float)) else None
        medicamentos.append({
            "fila": i, "anio": anio, "solicitud": n.limpiar(f[2]), "numero": n.numero_registro(reg_original),
            "nombre": nombre, "principio": principio, "principio_en_certificado": en_cert,
            "fabricante": n.limpiar(f[7]), "distribuidora": n.limpiar(f[8]), "titular": n.limpiar(f[9]),
            "empaque": n.limpiar(f[10]), "forma": n.limpiar(f[11]), "vence": vence,
            "estatus_fuente": n.plano(f[14]),
        })

    # Un número de registro puede amparar varias marcas: la ficha es número + nombre.
    grupos = defaultdict(list)
    for m in medicamentos:
        grupos[(m["numero"] or f"SOL:{m['solicitud']}", n.clave(m["nombre"]) or m["nombre"])].append(m)

    fichas, tramites = [], []
    for (num, cl), ms in grupos.items():
        ms.sort(key=lambda m: (m["vence"], m["anio"] or 0, -m["fila"]), reverse=True)
        fid = hashlib.sha1(f"{num}|{cl}".encode()).hexdigest()[:16]
        a = ms[0]

        def dato(campo):  # el más reciente manda; si falta, el siguiente que lo tenga
            return next((m[campo] for m in ms if m[campo]), None)
        principio = dato("principio")
        fichas.append({
            "id": fid, "numero_registro": a["numero"], "nombre": a["nombre"], "principio_activo": principio,
            "principio_en_certificado": principio is None and any(m["principio_en_certificado"] for m in ms),
            "forma": dato("forma"), "empaque": dato("empaque"), "fabricante": dato("fabricante"),
            "fabricante_clave": n.clave_empresa(dato("fabricante")), "distribuidora": dato("distribuidora"),
            "titular": dato("titular"), "vence": a["vence"].isoformat(),
            "busqueda": " ".join(filter(None, [n.plano(a["nombre"]), n.plano(principio), a["numero"]])),
        })
        vistos = set()
        for m in ms:
            t = (m["solicitud"], m["vence"])
            if t in vistos:
                continue
            vistos.add(t)
            tramites.append({"ficha_id": fid, "solicitud": m["solicitud"], "vence": m["vence"].isoformat(),
                             "estatus_fuente": m["estatus_fuente"], "fila_origen": m["fila"]})
    return medicamentos, fichas, tramites, rechazos, desplazadas


def validar(filas, med, fichas, tramites, rechazos):
    ids = [f["id"] for f in fichas]
    reglas = {
        f"la fuente trae al menos {MIN_FILAS} filas": len(filas) >= MIN_FILAS,
        "menos de 1% de medicamentos rechazados": len(rechazos) < 0.01 * (len(med) + len(rechazos)),
        "ids de ficha únicos": len(ids) == len(set(ids)),
        "ningún trámite huérfano": {t["ficha_id"] for t in tramites} == set(ids),
        "todas las fichas con nombre y vencimiento": all(f["nombre"] and f["vence"] for f in fichas),
    }
    fallas = [r for r, ok in reglas.items() if not ok]
    if fallas:
        raise ErrorDeCalidad("NO-GO: " + "; ".join(fallas))
    return list(reglas)


def ejecutar(entrada, salida, hoy=None):
    hoy = hoy or dt.date.today()
    filas = leer(entrada)
    med, fichas, tramites, rechazos, desplazadas = transformar(filas)
    reglas = validar(filas, med, fichas, tramites, rechazos)
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    for nombre, datos in [("fichas", fichas), ("tramites", tramites), ("rechazos", rechazos)]:
        with open(salida / f"{nombre}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(datos[0]) if datos else ["fila"])
            w.writeheader()
            w.writerows(datos)
    vig = [f for f in fichas if f["vence"] >= hoy.isoformat()]
    informe = {
        "fecha_calculo": hoy.isoformat(), "sha256_fuente": hashlib.sha256(Path(entrada).read_bytes()).hexdigest(),
        "filas_fuente": len(filas), "filas_medicamentos": len(med) + len(rechazos),
        "rechazos": dict(Counter(r["motivo"] for r in rechazos)), "filas_con_celdas_desplazadas": desplazadas,
        "fuente_dice_vigente_pero_vencido": sum(m["estatus_fuente"] == "VIGENTE" and m["vence"] < hoy for m in med),
        "fichas": len(fichas), "fichas_vigentes": len(vig),
        "vigentes_sin_principio_activo": sum(not f["principio_activo"] for f in vig),
        "vigentes_sin_numero_valido": sum(not f["numero_registro"] for f in vig),
        "vigentes_vencen_en_90_dias": sum(f["vence"] <= (hoy + dt.timedelta(90)).isoformat() for f in vig),
        "fabricantes_vigentes_texto": len({f["fabricante"] for f in vig}),
        "fabricantes_vigentes_agrupados": len({f["fabricante_clave"] for f in vig}),
        "reglas_go": reglas,
    }
    (salida / "informe.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
    return informe


if __name__ == "__main__":
    try:
        print(json.dumps(ejecutar(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=2))
    except ErrorDeCalidad as e:
        sys.exit(str(e))
