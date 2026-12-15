from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import Bicicleta, SesionUsuario


class BaseEVA04(TestCase):
    def setUp(self):
        self.password = "Demo-2026-segura!"
        self.usuario = get_user_model().objects.create_user(username="ivan", password=self.password)
        self.datos = {"marca": "Trek", "modelo": "Marlin 5", "tipo": "mtb", "aro": "29",
                      "color": "Negro", "precio": "399990", "stock": 3, "descripcion": ""}
        self.bici = Bicicleta.objects.create(**self.datos)

    def url(self, nombre, *args):
        return reverse(f"bicicletas:{nombre}", args=args)

    def login_web(self, cliente=None):
        cliente = self.client if cliente is None else cliente
        respuesta = cliente.post(self.url("login"), {"username": self.usuario.username, "password": self.password})
        self.assertRedirects(respuesta, self.url("inicio"))
        return SesionUsuario.objects.get(session_key=cliente.session.session_key)


class SesionesTests(BaseEVA04):
    def test_vistas_protegidas(self):
        for nombre, args in [("inicio", ()), ("listar", ()), ("crear", ()), ("editar", (self.bici.pk,)),
                             ("eliminar", (self.bici.pk,)), ("sesiones", ())]:
            with self.subTest(vista=nombre):
                r = self.client.get(self.url(nombre, *args))
                self.assertEqual(r.status_code, 302)
                self.assertTrue(r.url.startswith(self.url("login") + "?next="))

    def test_login_incorrecto(self):
        r = self.client.post(self.url("login"), {"username": "ivan", "password": "incorrecta"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.context["form"].errors)
        self.assertFalse(SesionUsuario.objects.exists())
        self.assertFalse(Token.objects.exists())

    def test_login_crea_sesion_persistente_y_token(self):
        registro = self.login_web()
        cookie = self.client.cookies[settings.SESSION_COOKIE_NAME]
        self.assertGreater(int(cookie["max-age"]), 0)
        self.assertTrue(cookie["httponly"])
        self.assertEqual(registro.usuario, self.usuario)
        self.assertTrue(Session.objects.filter(session_key=registro.session_key).exists())
        self.assertTrue(Token.objects.filter(user=self.usuario).exists())
        # Simula un navegador reabierto conservando la cookie persistente.
        reabierto = Client()
        reabierto.cookies[settings.SESSION_COOKIE_NAME] = cookie.value
        self.assertEqual(reabierto.get(self.url("inicio")).status_code, 200)

    def test_expiracion(self):
        registro = self.login_web()
        SesionUsuario.objects.filter(pk=registro.pk).update(expira=timezone.now())
        self.assertEqual(self.client.get(self.url("inicio")).status_code, 302)
        self.assertFalse(Session.objects.filter(session_key=registro.session_key).exists())

    def test_logout_revoca_sesion_y_token(self):
        registro = self.login_web()
        token = Token.objects.get(user=self.usuario).key
        self.assertEqual(self.client.get(self.url("logout")).status_code, 405)
        self.assertRedirects(self.client.post(self.url("logout")), self.url("login"))
        registro.refresh_from_db()
        self.assertIsNotNone(registro.revocada)
        self.assertFalse(Session.objects.filter(session_key=registro.session_key).exists())
        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        self.assertEqual(api.get(self.url("api_lista")).status_code, 401)

    def test_revocar_otro_navegador(self):
        actual = self.login_web()
        segundo = Client()
        otra = self.login_web(segundo)
        self.assertNotEqual(actual.pk, otra.pk)
        self.assertContains(self.client.get(self.url("sesiones")), "Este navegador")
        self.assertRedirects(self.client.post(self.url("revocar_sesion", otra.pk)), self.url("sesiones"))
        otra.refresh_from_db()
        self.assertIsNotNone(otra.revocada)
        self.assertEqual(segundo.get(self.url("inicio")).status_code, 302)
        self.assertEqual(self.client.get(self.url("inicio")).status_code, 200)

    def test_no_puede_revocar_sesion_ajena(self):
        self.login_web()
        otro = get_user_model().objects.create_user(username="otro", password=self.password)
        cliente = Client()
        cliente.post(self.url("login"), {"username": otro.username, "password": self.password})
        registro = SesionUsuario.objects.get(usuario=otro)
        self.assertEqual(self.client.post(self.url("revocar_sesion", registro.pk)).status_code, 404)
        registro.refresh_from_db()
        self.assertIsNone(registro.revocada)

    def test_csrf_en_login(self):
        cliente = Client(enforce_csrf_checks=True)
        self.assertEqual(cliente.post(self.url("login"), {"username": "ivan", "password": self.password}).status_code, 403)

    def test_next_externo_no_redirige(self):
        r = self.client.post(self.url("login"), {"username": "ivan", "password": self.password, "next": "https://example.org/"})
        self.assertRedirects(r, self.url("inicio"))


class APITests(BaseEVA04):
    def setUp(self):
        super().setUp()
        self.api = APIClient()

    def autorizar(self):
        r = self.api.post(self.url("api_login"), {"username": "ivan", "password": self.password}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["token"], Token.objects.get(user=self.usuario).key)
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {r.data['token']}")
        return r.data["token"]

    def test_sin_token_o_invalido(self):
        self.assertEqual(self.api.get(self.url("api_lista")).status_code, 401)
        self.api.credentials(HTTP_AUTHORIZATION="Token invalido")
        self.assertEqual(self.api.get(self.url("api_lista")).status_code, 401)

    def test_cookie_web_no_autoriza_api(self):
        self.login_web()
        self.assertEqual(self.client.get(self.url("api_lista")).status_code, 401)

    def test_login_api_invalido(self):
        r = self.api.post(self.url("api_login"), {"username": "ivan", "password": "incorrecta"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Token.objects.exists())

    def test_get_lista_detalle(self):
        self.autorizar()
        r = self.api.get(self.url("api_lista"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data[0]["id"], self.bici.pk)
        r = self.api.get(self.url("api_detalle", self.bici.pk))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["modelo"], "Marlin 5")

    def test_post_persistente(self):
        self.autorizar()
        r = self.api.post(self.url("api_lista"), {**self.datos, "modelo": "Marlin 6"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertTrue(Bicicleta.objects.filter(pk=r.data["id"], modelo="Marlin 6").exists())

    def test_put_persistente(self):
        self.autorizar()
        r = self.api.put(self.url("api_detalle", self.bici.pk), {**self.datos, "stock": 7}, format="json")
        self.assertEqual(r.status_code, 200)
        self.bici.refresh_from_db()
        self.assertEqual(self.bici.stock, 7)

    def test_delete_persistente(self):
        self.autorizar()
        r = self.api.delete(self.url("api_detalle", self.bici.pk))
        self.assertEqual(r.status_code, 204)
        self.assertFalse(Bicicleta.objects.filter(pk=self.bici.pk).exists())

    def test_invalidos_no_persisten(self):
        self.autorizar()
        for campo, valor in [("precio", 0), ("precio", "abc"), ("stock", -1), ("stock", 1.5),
                             ("marca", " "), ("tipo", "invalido"), ("aro", "99")]:
            with self.subTest(campo=campo, valor=valor):
                r = self.api.post(self.url("api_lista"), {**self.datos, campo: valor}, format="json")
                self.assertEqual(r.status_code, 400)
                self.assertIn(campo, r.data)
        self.assertEqual(Bicicleta.objects.count(), 1)
        r = self.api.put(self.url("api_detalle", self.bici.pk), {**self.datos, "precio": 0}, format="json")
        self.assertEqual(r.status_code, 400)
        self.bici.refresh_from_db()
        self.assertEqual(self.bici.precio, 399990)

    def test_id_inexistente(self):
        self.autorizar()
        url = self.url("api_detalle", 999999)
        self.assertEqual(self.api.get(url).status_code, 404)
        self.assertEqual(self.api.put(url, self.datos, format="json").status_code, 404)
        self.assertEqual(self.api.delete(url).status_code, 404)

    def test_logout_api_invalida_token(self):
        anterior = self.autorizar()
        self.assertEqual(self.api.post(self.url("api_logout")).status_code, 204)
        self.assertEqual(self.api.get(self.url("api_lista")).status_code, 401)
        self.assertNotEqual(self.autorizar(), anterior)
