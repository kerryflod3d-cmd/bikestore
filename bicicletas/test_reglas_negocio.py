from django.db import DatabaseError, transaction
from rest_framework.test import APIClient
from rest_framework.authtoken.models import Token

from .models import Bicicleta
from .test_eva04 import BaseEVA04


class ReglasNegocioTests(BaseEVA04):
    def setUp(self):
        super().setUp()
        self.login_web()
        self.api = APIClient()
        self.api.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.get(user=self.usuario).key)

    def test_web_rechaza_limites_y_textos(self):
        casos = [("precio", 9999), ("precio", 20000001), ("stock", 501),
                 ("marca", "A"), ("modelo", "---"), ("color", "!!"), ("descripcion", "x" * 1001)]
        for campo, valor in casos:
            with self.subTest(campo=campo, valor=valor if campo != "descripcion" else "1001 caracteres"):
                r = self.client.post(self.url("crear"), {**self.datos, "modelo": "Nuevo", campo: valor})
                self.assertIn(campo, r.context["form"].errors)
        self.assertEqual(Bicicleta.objects.count(), 1)

    def test_api_rechaza_limites_y_textos(self):
        for campo, valor in [("precio", 9999), ("precio", 20000001), ("stock", 501),
                             ("marca", "A"), ("modelo", "---"), ("color", "!!"), ("descripcion", "x" * 1001)]:
            with self.subTest(campo=campo):
                r = self.api.post(self.url("api_lista"), {**self.datos, "modelo": "Nuevo", campo: valor}, format="json")
                self.assertEqual(r.status_code, 400)
                self.assertIn(campo, r.data)
        self.assertEqual(Bicicleta.objects.count(), 1)

    def test_extremos_validos_web_y_api(self):
        r = self.client.post(self.url("crear"), {**self.datos, "modelo": "Minimo", "precio": 10000, "stock": 0})
        self.assertRedirects(r, self.url("listar"))
        r = self.api.post(self.url("api_lista"), {**self.datos, "modelo": "Maximo", "precio": 20000000, "stock": 500}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Bicicleta.objects.count(), 3)

    def test_duplicados_y_normalizacion(self):
        datos = {**self.datos, "marca": "  Trek  ", "modelo": " Marlin   5 "}
        r = self.client.post(self.url("crear"), datos)
        self.assertTrue(r.context["form"].non_field_errors())
        r = self.api.post(self.url("api_lista"), datos, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.api.post(self.url("api_lista"), {**datos, "color": " Azul   oscuro "}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Bicicleta.objects.get(pk=r.data["id"]).color, "Azul oscuro")
        self.assertEqual(Bicicleta.objects.count(), 2)

    def test_edicion_no_duplica_y_rechaza_fuera_de_rango(self):
        r = self.api.put(self.url("api_detalle", self.bici.pk), {**self.datos, "stock": 500}, format="json")
        self.assertEqual(r.status_code, 200)
        r = self.api.put(self.url("api_detalle", self.bici.pk), {**self.datos, "stock": 501}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.post(self.url("editar", self.bici.pk), {**self.datos, "precio": 600000000})
        self.assertIn("precio", r.context["form"].errors)
        self.bici.refresh_from_db()
        self.assertEqual(self.bici.stock, 500)
        self.assertEqual(self.bici.precio, 399990)

    def test_bd_protege_rangos_y_referencia(self):
        for datos in ({"precio": 9999}, {"precio": 20000001}, {"stock": 501}):
            with self.assertRaises(DatabaseError), transaction.atomic():
                Bicicleta.objects.filter(pk=self.bici.pk).update(**datos)
        with self.assertRaises(DatabaseError), transaction.atomic():
            Bicicleta.objects.create(**self.datos)
        self.assertEqual(Bicicleta.objects.count(), 1)

    def test_presentacion_precio_y_stock_bajo(self):
        r = self.client.get(self.url("listar"))
        self.assertContains(r, "$399.990")
        self.assertContains(r, "Stock bajo")
