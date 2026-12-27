"""Funciones puras de normalización. No inventan datos: lo ausente queda en None."""
import re
import unicodedata

VACIOS = {"", "N/D", "ND", "N/A", "NAN", "NONE", "NO ESPECIFICADO"}
# Textos que remiten al certificado en papel: el dato existe, pero no en este archivo.
REMITE_A_CERTIFICADO = re.compile(r"^(VER|SEGUN|ESPECIFICAD\w+).*(DORSO|ANEXO)|^AL DORSO$|^MULTICOMPOSICION$")
_SOCIEDAD = re.compile(r"\b(S\.? ?R\.? ?L|S\.? ?A\.? ?S|S\.? ?A|LTD|LIMITED|INC|CORP|PVT)\b\.?")


def limpiar(v):
    """Quita espacios repetidos y caracteres invisibles; devuelve None si está vacío."""
    if v is None:
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)  # Excel entrega 12921 como 12921.0
    s = str(v).replace("\u00ad", "").replace("\u200b", "").replace("\ufeff", "")
    s = re.sub(r"\s+", " ", s).strip()
    return None if s.upper() in VACIOS else s


def plano(v):
    """Mayúsculas sin acentos ni símbolos de marca. Para comparar y buscar."""
    s = limpiar(v)
    if s is None:
        return None
    s = re.sub(r"[®™©@]", " ", s)
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).upper()
    return re.sub(r"\s+", " ", s).strip() or None


def clave(v):
    """Solo letras, números y separadores decimales: conserva 0.5 distinto de 5."""
    s = plano(v)
    if s is None:
        return None
    s = re.sub(r"(?<=\d),(?=\d)", ".", s)
    s = re.sub(r"(?<!\d)\.|\.(?!\d)", "", s)
    return re.sub(r"[^A-Z0-9.]", "", s) or None


def clave_empresa(v):
    s = plano(v)
    return None if s is None else (re.sub(r"[^A-Z0-9]", "", _SOCIEDAD.sub("", s)) or None)


def numero_registro(v):
    """Devuelve el número normalizado, o None si es un relleno ('0', '0000-0000')."""
    s = plano(v)
    if s is None:
        return None
    s = re.sub(r"\s*-\s*", "-", s)
    s = re.sub(r"^PRS-?\s*(ME|M)[-\s]*(?=\d)", r"PRS-\1-", s)
    s = re.sub(r"^(RM|PN|RN)[-\s]+(?=\d)", r"\1", s)
    digitos = re.sub(r"\D", "", s)
    return s if len(digitos) >= 3 and int(digitos) > 0 else None


def principio_activo(v):
    """(texto, solo_en_certificado)."""
    s = limpiar(v)
    if s is None:
        return None, False
    return (None, True) if REMITE_A_CERTIFICADO.search(plano(s) or "") else (s, False)
