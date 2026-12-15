"""Regresiones adicionales de EVA04; se ejecutan en una BD de prueba de Django."""
from django.conf import settings
from django.contrib.sessions.models import Session
from django.test import Client
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import Bicicleta
from .test_eva04 import BaseEVA04


class RegresionesV6(BaseEVA04):
    def api_autenticada(self):
        api = APIClient()
        respuesta = api.post(self.url('api_login'), {
            'username': self.usuario.username, 'password': self.password,
        }, format='json')
        self.assertEqual(respuesta.status_code, 200)
        api.credentials(HTTP_AUTHORIZATION='Token ' + respuesta.data['token'])
        return api, respuesta

    def test_escrituras_api_sin_token(self):
        api = APIClient()
        detalle = self.url('api_detalle', self.bici.pk)
        self.assertEqual(api.post(self.url('api_lista'), self.datos, format='json').status_code, 401)
        self.assertEqual(api.put(detalle, self.datos, format='json').status_code, 401)
        self.assertEqual(api.delete(detalle).status_code, 401)
        self.assertEqual(Bicicleta.objects.count(), 1)

    def test_patch_no_permitido(self):
        api, _ = self.api_autenticada()
        respuesta = api.patch(self.url('api_detalle', self.bici.pk), {'stock': 10}, format='json')
        self.assertEqual(respuesta.status_code, 405)
        self.bici.refresh_from_db()
        self.assertEqual(self.bici.stock, 3)

    def test_put_incompleto_no_modifica_registro(self):
        api, _ = self.api_autenticada()
        respuesta = api.put(self.url('api_detalle', self.bici.pk), {'stock': 10}, format='json')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('marca', respuesta.data)
        self.bici.refresh_from_db()
        self.assertEqual(self.bici.stock, 3)

    def test_login_api_token_sin_cache(self):
        _, respuesta = self.api_autenticada()
        self.assertIn('no-store', respuesta.headers['Cache-Control'])

    def test_vistas_no_exponen_credenciales(self):
        registro = self.login_web()
        token = Token.objects.get(user=self.usuario).key
        for nombre in ('inicio', 'listar', 'sesiones'):
            with self.subTest(nombre=nombre):
                respuesta = self.client.get(self.url(nombre))
                self.assertNotContains(respuesta, token)
                self.assertNotContains(respuesta, registro.session_key)
                self.assertIn('no-store', respuesta.headers['Cache-Control'])

    def test_revocacion_sin_csrf_no_modifica_sesion(self):
        registro = self.login_web()
        cliente = Client(enforce_csrf_checks=True)
        cliente.cookies[settings.SESSION_COOKIE_NAME] = registro.session_key
        respuesta = cliente.post(self.url('revocar_sesion', registro.pk))
        self.assertEqual(respuesta.status_code, 403)
        registro.refresh_from_db()
        self.assertIsNone(registro.revocada)
        self.assertTrue(Session.objects.filter(session_key=registro.session_key).exists())

    def test_texto_de_producto_se_escapa_en_html(self):
        self.login_web()
        self.bici.modelo = '<script>alert(1)</script>'
        self.bici.save(update_fields=['modelo'])
        respuesta = self.client.get(self.url('listar'))
        self.assertNotContains(respuesta, '<script>alert(1)</script>')
        self.assertContains(respuesta, '&lt;script&gt;alert(1)&lt;/script&gt;')

    def test_catalogo_vacio(self):
        self.login_web()
        Bicicleta.objects.all().delete()
        respuesta = self.client.get(self.url('listar'))
        self.assertContains(respuesta, 'No se encontraron bicicletas')
