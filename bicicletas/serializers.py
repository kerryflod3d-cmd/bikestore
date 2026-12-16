from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator
from .models import Bicicleta
from .validators import (PRECIO_MIN, PRECIO_MAX, STOCK_MAX, CAMPOS_REFERENCIA,
                         MENSAJE_DUPLICADO, normalizar_nombre, texto_con_alfanumerico)


class NombreAPIField(serializers.CharField):
    def to_internal_value(self, data):
        return normalizar_nombre(super().to_internal_value(data))


class BicicletaSerializer(serializers.ModelSerializer):
    marca = NombreAPIField(min_length=2, max_length=60, validators=[texto_con_alfanumerico])
    modelo = NombreAPIField(min_length=1, max_length=100, validators=[texto_con_alfanumerico])
    color = NombreAPIField(min_length=2, max_length=50, validators=[texto_con_alfanumerico])
    precio = serializers.DecimalField(max_digits=10, decimal_places=0, min_value=PRECIO_MIN, max_value=PRECIO_MAX)
    stock = serializers.IntegerField(min_value=0, max_value=STOCK_MAX, required=True)

    class Meta:
        model = Bicicleta
        fields = ("id", "marca", "modelo", "tipo", "aro", "color", "precio", "stock", "descripcion", "fecha_registro")
        read_only_fields = ("id", "fecha_registro")
        validators = [UniqueTogetherValidator(queryset=Bicicleta.objects.all(), fields=CAMPOS_REFERENCIA, message=MENSAJE_DUPLICADO)]

    def create(self, validated_data):
        return self._guardar(super().create, validated_data)

    def update(self, instance, validated_data):
        return self._guardar(super().update, instance, validated_data)

    @staticmethod
    def _guardar(operacion, *args):
        try:
            with transaction.atomic():
                return operacion(*args)
        except IntegrityError as exc:
            # Si otra solicitud guardó la misma referencia tras la validación.
            if exc.args and exc.args[0] == 1062:
                raise serializers.ValidationError({"non_field_errors": [MENSAJE_DUPLICADO]}) from exc
            raise
