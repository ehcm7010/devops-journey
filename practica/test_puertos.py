import pytest

from puertos import PUERTO_MAXIMO, leer_puerto, leer_puertos


def test_puerto_valido():
    assert leer_puerto("8000") == 8000


def test_limites_validos():
    assert leer_puerto("1") == 1
    assert leer_puerto(str(PUERTO_MAXIMO)) == PUERTO_MAXIMO


def test_texto_no_numerico():
    with pytest.raises(ValueError):
        leer_puerto("abc")


def test_fuera_de_rango():
    with pytest.raises(ValueError, match="fuera de rango"):
        leer_puerto("0")
    with pytest.raises(ValueError, match="fuera de rango"):
        leer_puerto(str(PUERTO_MAXIMO + 1))


@pytest.mark.parametrize("texto, esperado", [
    ("22", 22),
    ("443", 443),
    ("5432", 5432),
])
def test_varios_puertos_validos(texto, esperado):
    assert leer_puerto(texto) == esperado


def test_leer_puertos_mezcla():
    validos, errores = leer_puertos(["8000", "abc", "0", "3000"])
    assert validos == [8000, 3000]
    assert len(errores) == 2
