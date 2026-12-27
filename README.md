# FarmaData RD

Portal independiente de consulta de medicamentos registrados en República Dominicana. No da consejo médico.

## Estado
Sprint 0: datos del registro sanitario listos. Pendiente: precios y farmacias (PROMESE/CAL) y la web.

## Uso
```bash
pip install -r requirements.txt
python -m pytest
mkdir fuente   # coloca aquí el XLSX de datos.gob.do
PYTHONPATH=etl python -m farmadata.pipeline fuente/ARCHIVO.xlsx data
psql "$DATABASE_URL" -f db/cargar.sql
```
En PowerShell: `$env:PYTHONPATH="etl"` antes de ejecutar `python -m farmadata.pipeline ...`

Si la fuente cambia de columnas o llega incompleta, el pipeline termina con NO-GO y no escribe nada.
La carga es una transacción: o entra completa o queda la versión anterior.

## Datos
Fuente: DIGEMAPS / Ministerio de Salud Pública, vía
https://datos.gob.do/dataset/registro-sanitario-de-productos-farmaceuticos (licencia ODbL).
Los CSV de `data/` son una base derivada y se comparten bajo la misma licencia ODbL.
Ver `docs/calidad-datos.md`.
