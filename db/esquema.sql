CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE TABLE IF NOT EXISTS ficha (
  id text PRIMARY KEY,
  numero_registro text,
  nombre text NOT NULL,
  principio_activo text,
  principio_en_certificado boolean NOT NULL,
  forma text, empaque text, fabricante text, fabricante_clave text,
  distribuidora text, titular text,
  vence date NOT NULL,
  busqueda text NOT NULL
);
CREATE TABLE IF NOT EXISTS tramite (
  id bigserial PRIMARY KEY,
  ficha_id text NOT NULL REFERENCES ficha(id) ON DELETE CASCADE,
  solicitud text, vence date NOT NULL, estatus_fuente text, fila_origen integer NOT NULL
);
CREATE INDEX IF NOT EXISTS ficha_busqueda_trgm ON ficha USING gin (busqueda gin_trgm_ops);
CREATE INDEX IF NOT EXISTS ficha_numero ON ficha (numero_registro);
CREATE INDEX IF NOT EXISTS ficha_fabricante ON ficha (fabricante_clave);
CREATE INDEX IF NOT EXISTS ficha_vence ON ficha (vence);
CREATE INDEX IF NOT EXISTS tramite_ficha ON tramite (ficha_id);
-- La vigencia se calcula al consultar; nunca se guarda ni se copia de la fuente.
CREATE OR REPLACE VIEW ficha_publica AS
  SELECT f.*, f.vence >= (now() AT TIME ZONE 'America/Santo_Domingo')::date AS vigente FROM ficha f;
