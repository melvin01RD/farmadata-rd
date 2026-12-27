-- psql "$DATABASE_URL" -f db/cargar.sql   (desde la raíz del repo; todo o nada)
\set ON_ERROR_STOP on
BEGIN;
\i db/esquema.sql
TRUNCATE ficha, tramite RESTART IDENTITY;
\copy ficha FROM 'data/fichas.csv' WITH (FORMAT csv, HEADER true)
\copy tramite(ficha_id,solicitud,vence,estatus_fuente,fila_origen) FROM 'data/tramites.csv' WITH (FORMAT csv, HEADER true)
COMMIT;
ANALYZE ficha;
