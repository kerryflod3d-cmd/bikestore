"""Reglas comerciales compartidas por el modelo, la web y la API."""
from django.core.validators import RegexValidator

PRECIO_MIN = 10000
PRECIO_MAX = 20000000
STOCK_MAX = 500
DESCRIPCION_MAX = 1000
CAMPOS_REFERENCIA = ("marca", "modelo", "tipo", "aro", "color")
MENSAJE_DUPLICADO = "Ya existe una bicicleta con la misma marca, modelo, tipo, aro y color."
texto_con_alfanumerico = RegexValidator(
    regex=r"[^\W_]", message="Introduce al menos una letra o un número."
)


def normalizar_nombre(value):
    return " ".join(value.split())
