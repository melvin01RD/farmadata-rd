import datetime as dt
import pytest
from farmadata import normalizar as n
from farmadata.pipeline import ErrorDeCalidad, transformar, validar


def fila(reg="RM2023-0001", nombre="X 5 MG", vence=dt.date(2030, 1, 1), tipo="MEDICAMENTOS", sol="S01-1",
         anio=2024, principio="LOSARTAN", empaque="N/D", extra=()):
    return [anio, "MAYO", sol, reg, nombre, "N/D", principio, "LAB, S.R.L.", "D", "T", empaque, "TABLETA",
            "N/D", vence, "VIGENTE", tipo, *extra]


@pytest.mark.parametrize("v,esperado", [
    ("rm2023-0667", "RM2023-0667"), ("9999 -1234", "9999-1234"), ("PRS-ME- 2020-0001", "PRS-ME-2020-0001"),
    ("PRS-ME2020-0001", "PRS-ME-2020-0001"), ("PRS-\u00adME-2020-\u00ad0001", "PRS-ME-2020-0001"),
    ("RM-2020-0001", "RM2020-0001"), (12921.0, "12921"), (0.0, None), ("0", None), (0, None), ("0000-0000", None), ("N/D", None), (None, None)])
def test_numero_registro(v, esperado):
    assert n.numero_registro(v) == esperado


def test_la_clave_no_confunde_dosis():
    assert n.clave("CLONAZEPAM 0.5 MG") != n.clave("CLONAZEPAM 5 MG")
    assert n.clave("X 0,5 mg") == n.clave("X® 0.5 MG")
    assert n.clave("APIXAN®  5") == n.clave("Apixan 5")


def test_empresa_agrupa_variantes():
    assert n.clave_empresa("LABORATORIOS ALFA, S.R.L") == n.clave_empresa("Laboratorios Alfa, S.R.L.")


@pytest.mark.parametrize("v,esperado", [("VER AL DORSO", (None, True)), ("MULTICOMPOSICIÓN", (None, True)),
                                        ("N/D", (None, False)), ("Losartan", ("Losartan", False))])
def test_principio(v, esperado):
    assert n.principio_activo(v) == esperado


def test_une_duplicados_y_completa_vacios():
    _, f, t, _, _ = transformar([fila(empaque="N/D"), fila(nombre="X® 5 mg", anio="N/D", empaque="BLISTER")])
    assert len(f) == 1 and len(t) == 1 and f[0]["empaque"] == "BLISTER"


def test_un_registro_con_dos_marcas_son_dos_fichas():
    _, f, *_ = transformar([fila(nombre="APIXABAN 5"), fila(nombre="PIXAGIL 5")])
    assert len(f) == 2 and len({x["id"] for x in f}) == 2


def test_renovacion_conserva_historial_y_ultimo_vencimiento():
    _, f, t, *_ = transformar([fila(vence=dt.date(2025, 1, 1), sol="A"), fila(vence=dt.date(2030, 1, 1), sol="B")])
    assert f[0]["vence"] == "2030-01-01" and len(t) == 2


def test_numeros_de_relleno_no_mezclan_productos():
    _, f, *_ = transformar([fila(reg="0", sol="A"), fila(reg="0", sol="B")])
    assert len(f) == 2


def test_rechaza_pruebas_y_sin_fecha_e_ignora_otros_tipos():
    _, f, _, r, _ = transformar([fila(reg="REG-PRUEBA"), fila(vence="N/D"), fila(tipo="COSMETICOS")])
    assert not f and [x["motivo"] for x in r] == ["registro de prueba del sistema", "sin fecha de vencimiento"]


def test_prueba_rapida_es_producto_real():
    _, f, _, r, _ = transformar([fila(nombre="PRUEBA RAPIDA 1-2-3")])
    assert len(f) == 1 and not r


def test_no_go_si_llega_un_archivo_corto():
    filas = [fila()]
    med, f, t, r, _ = transformar(filas)
    with pytest.raises(ErrorDeCalidad):
        validar(filas, med, f, t, r)
