"""Carga data/*.csv en PostgreSQL (Neon). Todo o nada: si algo falla, queda lo anterior.

Uso, desde la raíz del repo:  python db/cargar.py
Lee DATABASE_URL del entorno o del archivo .env (que Git ignora).
"""
import csv
import os
import sys
from pathlib import Path

import psycopg

RAIZ = Path(__file__).resolve().parent.parent
TRAMITE = "tramite(ficha_id,solicitud,vence,estatus_fuente,fila_origen)"


def url():
    valor = os.environ.get("DATABASE_URL")
    env = RAIZ / ".env"
    if not valor and env.exists():
        for linea in env.read_text(encoding="utf-8-sig").splitlines():
            nombre, _, resto = linea.partition("=")
            if nombre.strip() == "DATABASE_URL":
                valor = resto.strip().strip("\"'")
    if not valor:
        sys.exit("Falta DATABASE_URL. Ponla en el archivo .env de la raíz del repo.")
    return valor


def filas(nombre):
    with open(RAIZ / "data" / nombre, encoding="utf-8", newline="") as fh:
        return sum(1 for _ in csv.reader(fh)) - 1


def copiar(cur, destino, nombre):
    with cur.copy(f"COPY {destino} FROM STDIN WITH (FORMAT csv, HEADER true)") as copia:
        with open(RAIZ / "data" / nombre, "rb") as fh:
            while bloque := fh.read(1 << 16):
                copia.write(bloque)


def main():
    with psycopg.connect(url(), connect_timeout=30) as con, con.cursor() as cur:
        cur.execute((RAIZ / "db" / "esquema.sql").read_text(encoding="utf-8"))
        cur.execute("TRUNCATE ficha, tramite RESTART IDENTITY")
        copiar(cur, "ficha", "fichas.csv")
        copiar(cur, TRAMITE, "tramites.csv")
        for tabla, archivo in (("ficha", "fichas.csv"), ("tramite", "tramites.csv")):
            en_bd = cur.execute(f"SELECT count(*) FROM {tabla}").fetchone()[0]
            if en_bd != filas(archivo):
                raise SystemExit(f"NO-GO: {tabla} tiene {en_bd} filas y {archivo} {filas(archivo)}. No se guardó nada.")
            print(f"{tabla}: {en_bd} filas")
        vigentes = cur.execute("SELECT count(*) FROM ficha_publica WHERE vigente").fetchone()[0]
        print(f"vigentes hoy: {vigentes}")
        cur.execute("ANALYZE ficha")
    print("GO: carga completa")


if __name__ == "__main__":
    main()
