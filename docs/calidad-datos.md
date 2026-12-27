# Calidad del registro sanitario (calculado el 27/12/2026)

| Medida | Valor |
|---|---|
| Filas en la fuente | 110,638 |
| Filas de tipo MEDICAMENTOS | 53,620 |
| Fichas tras unir duplicados | 46,725 |
| Fichas con vencimiento futuro | 25,547 |
| Filas rechazadas | 9 (`data/rechazos.csv`) |

## Hallazgos y decisiones

1. **El estatus de la fuente no es confiable.** 3,106 filas dicen VIGENTE con fecha ya vencida.
   Decisión: la vigencia se calcula con la fecha, en cada consulta (vista `ficha_publica`).
2. **Más de la mitad del archivo no son medicamentos** (cosméticos, material médico y otros). Se excluyen.
3. **Un número de registro puede tener varios nombres**: ocurre en 656 números vigentes. Parte son marcas
   distintas y parte variantes de escritura. Decisión: ficha = número + nombre normalizado. Es conservador:
   puede quedar algún duplicado visible, pero no se mezclan productos distintos.
4. **3,470 fichas vigentes no traen el principio activo**; casi todas dicen "VER AL DORSO" o "MULTICOMPOSICION".
   La web debe decir que el dato no está en la fuente.
5. **Números de relleno** ("0", "0000-0000"): 25 fichas vigentes. Se muestran sin número.
6. **Fabricantes**: 4,137 escrituras distintas se agrupan en 2,162. La agrupación es automática y falta revisarla.
7. **Sinónimos**: entre fichas vigentes, ACETAMINOFEN aparece en 384 y PARACETAMOL en 203. El buscador debe unirlos.
8. **12 filas traen celdas desplazadas** a la derecha de la tabla. Se leen solo las 16 columnas oficiales.

## Límites
- Registro vigente no significa disponible en farmacias ni descarta que haya una alerta sanitaria.
- La concentración viene mezclada en el nombre o la forma, sin columna propia.
