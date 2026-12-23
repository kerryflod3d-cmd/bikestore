from django.db import DatabaseError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from .models import Bicicleta


class InventarioTests(TestCase):
    def setUp(self):
        self.datos = {
            "marca": "Trek", "modelo": "Marlin 5", "tipo": "mtb", "aro": "29",
            "color": "Negro", "precio": "399990", "stock": "3", "descripcion": "",
        }
        self.bicicleta = Bicicleta.objects.create(**self.datos)

    def url(self, nombre, pk=None):
        return reverse(f"bicicletas:{nombre}", args=[pk] if pk is not None else [])

    def test_inicio(self):
        respuesta = self.client.get(self.url("inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["total_referencias"], 1)
        self.assertEqual(respuesta.context["total_stock"], 3)
        self.assertEqual(respuesta.context["sin_stock"], 0)

    def test_listar(self):
        respuesta = self.client.get(self.url("listar"))
        self.assertContains(respuesta, "Marlin 5")

    def test_busqueda_y_filtro(self):
        Bicicleta.objects.create(**{**self.datos, "marca": "Oxford", "modelo": "Orion", "tipo": "urbana"})
        respuesta = self.client.get(self.url("listar"), {"q": "marlin", "tipo": "mtb"})
        self.assertContains(respuesta, "Marlin 5")
        self.assertNotContains(respuesta, "Orion")

    def test_formulario_crear(self):
        respuesta = self.client.get(self.url("crear"))
        self.assertTemplateUsed(respuesta, "crear.html")
        self.assertContains(respuesta, "Registrar bicicleta")

    def test_crear_persiste_en_bd(self):
        respuesta = self.client.post(self.url("crear"), {**self.datos, "modelo": "Marlin 6"})
        self.assertRedirects(respuesta, self.url("listar"))
        self.assertTrue(Bicicleta.objects.filter(modelo="Marlin 6").exists())
        self.assertEqual(Bicicleta.objects.count(), 2)

    def test_rechazar_datos_invalidos(self):
        casos = [("marca", ""), ("modelo", "   "), ("precio", "0"), ("precio", "-1"),
                 ("precio", "abc"), ("precio", "1.5"), ("stock", "-1"),
                 ("stock", "1.5"), ("stock", ""), ("tipo", "invalido"), ("aro", "100")]
        for campo, valor in casos:
            with self.subTest(campo=campo, valor=valor):
                respuesta = self.client.post(self.url("crear"), {**self.datos, campo: valor})
                self.assertEqual(respuesta.status_code, 200)
                self.assertIn(campo, respuesta.context["form"].errors)
                self.assertEqual(Bicicleta.objects.count(), 1)

    def test_stock_cero_es_valido(self):
        respuesta = self.client.post(self.url("crear"), {**self.datos, "modelo": "Sin stock", "stock": "0"})
        self.assertRedirects(respuesta, self.url("listar"))
        self.assertTrue(Bicicleta.objects.filter(modelo="Sin stock", stock=0).exists())

    def test_formulario_editar_precargado(self):
        respuesta = self.client.get(self.url("editar", self.bicicleta.pk))
        self.assertTemplateUsed(respuesta, "editar.html")
        self.assertEqual(respuesta.context["form"].initial["modelo"], "Marlin 5")

    def test_editar_no_duplica_registro(self):
        respuesta = self.client.post(self.url("editar", self.bicicleta.pk), {**self.datos, "precio": "419990", "stock": "6", "version":self.bicicleta.version})
        self.assertRedirects(respuesta, self.url("listar"))
        self.bicicleta.refresh_from_db()
        self.assertEqual(self.bicicleta.precio, 419990)
        self.assertEqual(self.bicicleta.stock, 6)
        self.assertEqual(Bicicleta.objects.count(), 1)

    def test_editar_invalido_no_modifica_bd(self):
        respuesta = self.client.post(self.url("editar", self.bicicleta.pk), {**self.datos, "precio": "0"})
        self.assertIn("precio", respuesta.context["form"].errors)
        self.bicicleta.refresh_from_db()
        self.assertEqual(self.bicicleta.precio, 399990)

    def test_get_eliminar_solo_confirma(self):
        respuesta = self.client.get(self.url("eliminar", self.bicicleta.pk))
        self.assertTemplateUsed(respuesta, "eliminar.html")
        self.assertTrue(Bicicleta.objects.filter(pk=self.bicicleta.pk).exists())

    def test_post_eliminar_borra_registro(self):
        respuesta = self.client.post(self.url("eliminar", self.bicicleta.pk),{"version":self.bicicleta.version})
        self.assertRedirects(respuesta, self.url("listar"))
        self.assertFalse(Bicicleta.objects.filter(pk=self.bicicleta.pk).exists())

    def test_id_inexistente_devuelve_404(self):
        for nombre in ("editar", "eliminar"):
            self.assertEqual(self.client.get(self.url(nombre, 999999)).status_code, 404)

    def test_post_sin_csrf_es_rechazado(self):
        cliente = Client(enforce_csrf_checks=True)
        respuesta = cliente.post(self.url("eliminar", self.bicicleta.pk))
        self.assertEqual(respuesta.status_code, 403)
        self.assertTrue(Bicicleta.objects.filter(pk=self.bicicleta.pk).exists())

    def test_busqueda_independiente(self):
        Bicicleta.objects.create(**{**self.datos, "marca": "Oxford", "modelo": "Orion"})
        for consulta in ("trek", "marlin"):
            with self.subTest(consulta=consulta):
                respuesta = self.client.get(self.url("listar"), {"q": consulta})
                self.assertContains(respuesta, "Marlin 5")
                self.assertNotContains(respuesta, "Orion")

    def test_filtro_independiente(self):
        Bicicleta.objects.create(**{**self.datos, "marca": "Oxford", "modelo": "Orion", "tipo": "urbana"})
        respuesta = self.client.get(self.url("listar"), {"tipo": "urbana"})
        self.assertContains(respuesta, "Orion")
        self.assertNotContains(respuesta, "Marlin 5")

    def test_metodos_http_no_permitidos(self):
        self.assertEqual(self.client.post(self.url("inicio")).status_code, 405)
        self.assertEqual(self.client.post(self.url("listar")).status_code, 405)
        self.assertEqual(self.client.put(self.url("crear")).status_code, 405)
        self.assertEqual(self.client.put(self.url("editar", self.bicicleta.pk)).status_code, 405)
        self.assertEqual(self.client.delete(self.url("eliminar", self.bicicleta.pk)).status_code, 405)
        self.assertEqual(Bicicleta.objects.count(), 1)

    def test_bd_rechaza_precio_cero(self):
        # update() evita el formulario: comprobamos la restricción de la BD.
        with self.assertRaises(DatabaseError), transaction.atomic():
            Bicicleta.objects.filter(pk=self.bicicleta.pk).update(precio=0)
        self.bicicleta.refresh_from_db()
        self.assertEqual(self.bicicleta.precio, 399990)

    def test_bd_rechaza_stock_negativo(self):
        # MariaDB en modo estricto rechaza valores fuera del rango UNSIGNED.
        with self.assertRaises(DatabaseError), transaction.atomic():
            Bicicleta.objects.filter(pk=self.bicicleta.pk).update(stock=-1)
        self.bicicleta.refresh_from_db()
        self.assertEqual(self.bicicleta.stock, 3)

from django.db import OperationalError
from unittest.mock import patch
import json
from django.test import override_settings

class ApiTests(TestCase):
    def setUp(self):
        self.datos={"marca":"Trek","modelo":"Demo","tipo":"mtb","aro":"29","color":"Negro",
                    "precio":399990,"stock":3,"descripcion":""}
        self.b=Bicicleta.objects.create(**self.datos)
        self.base=reverse("bicicletas:api_coleccion")
        self.detail=reverse("bicicletas:api_detalle",args=[self.b.pk])
        self.secure=Client(enforce_csrf_checks=True)
        self.secure.get(self.base)
        self.token=self.secure.cookies["csrftoken"].value
    def req(self,method,url=None,data=None,**kwargs):
        if method in ("PUT","PATCH","DELETE") and (url or self.detail)==self.detail:
            tag=self.secure.get(self.detail).headers.get("ETag")
            if tag: kwargs.setdefault("HTTP_IF_MATCH",tag)
        return self.secure.generic(method,url or self.detail, json.dumps(data) if data is not None else "",
            content_type="application/json",HTTP_X_CSRFTOKEN=self.token,**kwargs)
    def test_get_collection(self):
        r=self.secure.get(self.base)
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["results"][0]["id"],self.b.pk)
    def test_get_detail(self):
        self.assertEqual(self.secure.get(self.detail).json()["precio"],399990)
    def test_head(self):
        self.assertEqual(self.secure.head(self.detail).content,b"")
    def test_options(self):
        r=self.req("OPTIONS"); self.assertEqual(r.status_code,204); self.assertIn("PATCH",r["Allow"])
    def test_post_location_and_persistence(self):
        r=self.req("POST",self.base,{**self.datos,"modelo":"New"}); self.assertEqual(r.status_code,201)
        self.assertTrue(Bicicleta.objects.filter(pk=r.json()["id"],modelo="New").exists())
        self.assertEqual(self.secure.get(r["Location"]).status_code,200)
    def test_put_complete(self):
        r=self.req("PUT",data={**self.datos,"precio":450000})
        self.assertEqual(r.status_code,200); self.b.refresh_from_db(); self.assertEqual(self.b.precio,450000)
        self.assertEqual(Bicicleta.objects.count(),1)
    def test_put_missing(self):
        self.assertEqual(self.req("PUT",data={"stock":5}).status_code,400)
        self.b.refresh_from_db(); self.assertEqual(self.b.stock,3)
    def test_patch_only_stock(self):
        r=self.req("PATCH",data={"stock":5}); self.assertEqual(r.status_code,200)
        self.b.refresh_from_db(); self.assertEqual(self.b.stock,5); self.assertEqual(self.b.precio,399990)
    def test_patch_empty(self):
        self.assertEqual(self.req("PATCH",data={}).status_code,400)
    def test_delete(self):
        self.assertEqual(self.req("DELETE").status_code,204); self.assertFalse(Bicicleta.objects.filter(pk=self.b.pk).exists())
        self.assertEqual(self.req("DELETE").status_code,404)
    def test_invalid_payloads(self):
        for field,value in [("marca"," " ),("marca","x"*61),("modelo","x"*101),("color","x"*51),
           ("descripcion","x"*1001),("precio",0),("precio",10**10),("precio",1.5),("stock",-1),
           ("stock",1000001),("stock",True),("stock",None),("tipo","avion"),("aro","100"),("id",3)]:
            with self.subTest(field=field,value=str(value)[:30]):
                r=self.req("POST",self.base,{**self.datos,field:value})
                self.assertEqual(r.status_code,400); self.assertIn(field,r.json()["campos"])
                self.assertEqual(Bicicleta.objects.count(),1)
    def test_nonobject(self):
        self.assertEqual(self.req("POST",self.base,[]).status_code,400)
    def test_malformed_json(self):
        r=self.secure.post(self.base,"{oops",content_type="application/json",HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(r.status_code,400)
    def test_content_type(self):
        r=self.secure.post(self.base,self.datos,HTTP_X_CSRFTOKEN=self.token); self.assertEqual(r.status_code,415)
    def test_too_large(self):
        r=self.secure.post(self.base,json.dumps({"descripcion":"a"*70000}),content_type="application/json",HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(r.status_code,413)
    def test_all_writes_require_csrf(self):
        for method,url in [("POST",self.base),("PUT",self.detail),("PATCH",self.detail),("DELETE",self.detail)]:
            self.assertEqual(self.secure.generic(method,url,"{}",content_type="application/json").status_code,403)
        self.assertEqual(Bicicleta.objects.count(),1)
    def test_other_origin_rejected(self):
        self.assertEqual(self.req("PATCH",data={"stock":8},HTTP_ORIGIN="https://untrusted.example").status_code,403)
    def test_unsupported_methods(self):
        for method,url in [("PUT",self.base),("POST",self.detail)]:
            r=self.req(method,url,{}); self.assertEqual(r.status_code,405); self.assertTrue(r["Allow"])
    def test_not_found(self):
        self.assertEqual(self.secure.get("/api/bicicletas/999999/").status_code,404)
    def test_xss_rendered_as_text(self):
        value="<script>alert(1)</script>"
        self.assertEqual(self.req("PATCH",data={"descripcion":value}).status_code,200)
        r=self.client.get(reverse("bicicletas:detalle",args=[self.b.pk]))
        self.assertContains(r,"&lt;script&gt;alert(1)&lt;/script&gt;",html=False)
        self.assertNotContains(r,value)
    def test_sql_injection_search(self):
        r=self.secure.get(self.base,{"q":"' OR 1=1 --"}); self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["count"],0)
    def test_whitespace_normalized(self):
        self.assertEqual(self.req("PATCH",data={"marca":"  Trek    Bikes  "}).status_code,200)
        self.b.refresh_from_db(); self.assertEqual(self.b.marca,"Trek Bikes")
    def test_api_missing_no_change(self):
        r=self.req("PATCH",data={"stock":-2})
        self.assertEqual(r.status_code,400); self.b.refresh_from_db(); self.assertEqual(self.b.stock,3)
    def test_no_login(self):
        self.assertEqual(self.client.get("/login/").status_code,404)
        self.assertEqual(self.client.get("/admin/").status_code,404)

class ExtraTests(TestCase):
    def setUp(self):
        self.data={"marca":"Scott","modelo":"Demo","tipo":"mtb","aro":"29","color":"Negro","precio":200,"stock":3,"descripcion":""}
        self.b=Bicicleta.objects.create(**self.data)
    def test_statistics_value(self):
        r=self.client.get("/")
        self.assertEqual(r.context["valor_stock"],600)
        self.assertEqual(r.context["bajo"],1)
        self.assertContains(r,"Mountain Bike")
    def test_filter_state_and_order(self):
        Bicicleta.objects.create(**{**self.data,"modelo":"Agotada","stock":0})
        r=self.client.get("/bicicletas/",{"estado":"agotado","orden":"precio_desc"})
        self.assertEqual(r.context["page"].paginator.count,1);self.assertContains(r,"Agotada")
    def test_page_bounds(self):
        for i in range(15): Bicicleta.objects.create(**{**self.data,"modelo":f"Modelo {i}"})
        r=self.client.get("/bicicletas/",{"page":2})
        self.assertEqual(r.context["page"].number,2); self.assertEqual(len(r.context["bicicletas"]),6)
        self.assertEqual(self.client.get("/bicicletas/",{"page":"999999"}).context["page"].number,2)
    def test_invalid_order_allowlist(self):
        r=self.client.get("/bicicletas/",{"orden":"';DROP TABLE X;"});self.assertEqual(r.context["orden"],"marca")
    def test_detail(self):
        self.assertContains(self.client.get(f"/bicicletas/{self.b.pk}/"),"Ficha de bicicleta")
    def test_db_constraints(self):
        from django.db import IntegrityError
        for changes in [{"stock":1000001},{"tipo":"invalido"},{"aro":"100"},{"marca":""},{"precio":0}]:
            with self.subTest(changes=changes):
                with self.assertRaises(IntegrityError),transaction.atomic():
                    Bicicleta.objects.filter(pk=self.b.pk).update(**changes)
    def test_503_web(self):
        with patch("bicicletas.views.Bicicleta.objects.all",side_effect=OperationalError("simulación")):
            with self.assertLogs("bicicletas.middleware","ERROR"):
                self.assertEqual(self.client.get("/").status_code,503)
    def test_503_api(self):
        with patch("bicicletas.views.Bicicleta.objects.all",side_effect=OperationalError("simulación")):
            with self.assertLogs("bicicletas.middleware","ERROR"):
                self.assertEqual(self.client.get("/api/bicicletas/").status_code,503)
    def test_demo_no_overwrite(self):
        from django.core.management import call_command
        from io import StringIO
        call_command("datos_demo",stdout=StringIO())
        self.assertEqual(Bicicleta.objects.count(),1)

from .models import Operacion
class RevisionR2Tests(TestCase):
    def setUp(self):
        self.data={"marca":"Prueba","modelo":"R2","tipo":"mtb","aro":"29","color":"Negro","precio":100000,"stock":5,"descripcion":""}
        self.b=Bicicleta.objects.create(**self.data)
        self.url=f"/api/bicicletas/{self.b.pk}/"
        self.base="/api/bicicletas/"
    def patch(self,body,tag=None):
        headers={"HTTP_IF_MATCH":tag} if tag else {}
        return self.client.patch(self.url,json.dumps(body),content_type="application/json",**headers)
    def test_etag_incrementa(self):
        self.assertEqual(self.client.get(self.url)["ETag"],'"v1"')
        r=self.patch({"stock":6},'"v1"');self.assertEqual(r.status_code,200);self.assertEqual(r["ETag"],'"v2"')
    def test_precondition_obligatoria(self):
        self.assertEqual(self.patch({"stock":6}).status_code,428)
        self.assertEqual(self.client.delete(self.url).status_code,428)
        self.b.refresh_from_db();self.assertEqual(self.b.stock,5)
    def test_stale_api_no_sobrescribe(self):
        self.assertEqual(self.patch({"stock":6},'"v1"').status_code,200)
        self.assertEqual(self.patch({"stock":10},'"v1"').status_code,412)
        self.b.refresh_from_db();self.assertEqual(self.b.stock,6);self.assertEqual(Operacion.objects.count(),1)
    def test_stale_delete_no_elimina(self):
        self.patch({"stock":6},'"v1"')
        self.assertEqual(self.client.delete(self.url,HTTP_IF_MATCH='"v1"').status_code,412)
        self.assertTrue(Bicicleta.objects.filter(pk=self.b.pk).exists())
    def test_stale_form_no_overwrite(self):
        self.patch({"stock":6},'"v1"')
        r=self.client.post(f"/bicicletas/{self.b.pk}/editar/",{**self.data,"stock":9,"version":1})
        self.assertEqual(r.status_code,409);self.b.refresh_from_db();self.assertEqual(self.b.stock,6)
    def test_confirm_duplicate_api(self):
        r=self.client.post(self.base,json.dumps(self.data),content_type="application/json")
        self.assertEqual(r.status_code,409);self.assertTrue(r.json()["duplicado"])
        self.assertEqual(Bicicleta.objects.count(),1)
        r=self.client.post(self.base,json.dumps(self.data),content_type="application/json",HTTP_X_CONFIRM_DUPLICATE="1")
        self.assertEqual(r.status_code,201);self.assertEqual(Bicicleta.objects.count(),2)
    def test_confirm_duplicate_web(self):
        r=self.client.post("/bicicletas/nueva/",self.data)
        self.assertEqual(r.status_code,409);self.assertContains(r,"Ya existe",status_code=409)
        r=self.client.post("/bicicletas/nueva/",{**self.data,"confirmar_duplicado":"1"})
        self.assertEqual(r.status_code,302)
    def test_create_log(self):
        r=self.client.post(self.base,json.dumps({**self.data,"modelo":"Otro"}),content_type="application/json")
        op=Operacion.objects.get(); self.assertEqual(op.accion,"crear");self.assertEqual(op.referencia,r.json()["id"]);self.assertEqual(op.antes,{});self.assertEqual(op.despues["modelo"],"Otro")
    def test_update_log_snapshots(self):
        self.patch({"stock":6},'"v1"')
        op=Operacion.objects.get();self.assertEqual(op.accion,"editar");self.assertEqual(op.antes["stock"],5);self.assertEqual(op.despues["stock"],6);self.assertEqual(op.despues["version"],2)
    def test_delete_log_persiste(self):
        r=self.client.delete(self.url,HTTP_IF_MATCH='"v1"');self.assertEqual(r.status_code,204)
        op=Operacion.objects.get();self.assertEqual(op.accion,"eliminar");self.assertEqual(op.antes["id"],self.b.pk);self.assertEqual(op.despues,{})
    def test_rollback_create_if_log_fails(self):
        with patch("bicicletas.services.log",side_effect=OperationalError("simulado")):
            with self.assertLogs("bicicletas.middleware","ERROR"):
                r=self.client.post(self.base,json.dumps({**self.data,"modelo":"Rollback"}),content_type="application/json")
        self.assertEqual(r.status_code,503);self.assertFalse(Bicicleta.objects.filter(modelo="Rollback").exists());self.assertEqual(Operacion.objects.count(),0)
    def test_rollback_update_if_log_fails(self):
        with patch("bicicletas.services.log",side_effect=OperationalError("simulado")):
            with self.assertLogs("bicicletas.middleware","ERROR"):
                r=self.patch({"stock":10},'"v1"')
        self.assertEqual(r.status_code,503);self.b.refresh_from_db();self.assertEqual(self.b.stock,5);self.assertEqual(self.b.version,1)
    def test_history_view(self):
        self.patch({"stock":6},'"v1"')
        r=self.client.get("/historial/");self.assertContains(r,"Edición");self.assertContains(r,"Prueba R2");self.assertContains(r,"Stock")
    def test_csv_filtered_and_escaped(self):
        import csv,io
        Bicicleta.objects.create(**{**self.data,"marca":"=SUM(1,2)","modelo":"csv"})
        r=self.client.get("/bicicletas/exportar/",{"q":"csv"})
        self.assertEqual(r.status_code,200);self.assertIn("bikestore-inventario.csv",r["Content-Disposition"])
        raw=b"".join(r.streaming_content).decode("utf-8-sig")
        lines=list(csv.reader(io.StringIO(raw)))
        self.assertEqual(len(lines),2);self.assertEqual(lines[1][1],"'=SUM(1,2)")
    def test_db_description_bound(self):
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError),transaction.atomic():Bicicleta.objects.filter(pk=self.b.pk).update(descripcion="x"*1001)
    def test_db_trim(self):
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError),transaction.atomic():Bicicleta.objects.filter(pk=self.b.pk).update(marca="   ")
    def test_db_version(self):
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError),transaction.atomic():Bicicleta.objects.filter(pk=self.b.pk).update(version=0)
    def test_dashboard_kpi_filter(self):
        r=self.client.get("/bicicletas/",{"estado":"disponible"});self.assertEqual(r.context["page"].paginator.count,1)

class RevisionR3Tests(TestCase):
    def setUp(self):
        from uuid import uuid4
        self.key=str(uuid4())
        self.data={"marca":"Trek","modelo":"R3","tipo":"mtb","aro":"29","color":"Negro","precio":100000,"stock":5,"descripcion":""}
        self.b=Bicicleta.objects.create(**self.data)
        self.base="/api/bicicletas/"
        self.url=f"{self.base}{self.b.pk}/"
    def post_once(self,body,key=None,**extra):
        return self.client.post(self.base,json.dumps(body),content_type="application/json",HTTP_IDEMPOTENCY_KEY=key or self.key,**extra)
    def patch(self,body,**extra):
        return self.client.patch(self.url,json.dumps(body),content_type="application/json",HTTP_IF_MATCH='"v1"',**extra)
    def test_idempotency_replay(self):
        data={**self.data,"modelo":"Nueva"}
        a=self.post_once(data);b=self.post_once(data)
        self.assertEqual((a.status_code,b.status_code),(201,201));self.assertEqual(a.json(),b.json())
        self.assertEqual(b["Idempotency-Replayed"],"true");self.assertEqual(Bicicleta.objects.count(),2)
        self.assertEqual(Operacion.objects.count(),1)
    def test_idempotency_different_payload(self):
        self.post_once({**self.data,"modelo":"A"})
        r=self.post_once({**self.data,"modelo":"B"})
        self.assertEqual(r.status_code,409);self.assertFalse(Bicicleta.objects.filter(modelo="B").exists())
    def test_idempotency_after_delete(self):
        a=self.post_once({**self.data,"modelo":"A"});pk=a.json()["id"]
        self.client.delete(f"{self.base}{pk}/",HTTP_IF_MATCH='"v1"')
        r=self.post_once({**self.data,"modelo":"A"})
        self.assertEqual(r.json()["id"],pk);self.assertEqual(r["Idempotency-Replayed"],"true")
        self.assertFalse(Bicicleta.objects.filter(pk=pk).exists())
    def test_invalid_idempotency_key(self):
        self.assertEqual(self.post_once({**self.data,"modelo":"A"},key="bad").status_code,400)
    def test_duplicate_rollback_key_then_confirm(self):
        from .models import SolicitudCreacion
        self.assertEqual(self.post_once(self.data).status_code,409)
        self.assertFalse(SolicitudCreacion.objects.exists())
        self.assertEqual(self.post_once(self.data,HTTP_X_CONFIRM_DUPLICATE="1").status_code,201)
    def test_failed_log_rolls_back_key(self):
        from unittest.mock import patch
        from .models import SolicitudCreacion
        with patch("bicicletas.services.log",side_effect=DatabaseError("failure")):
            with self.assertRaises(DatabaseError):
                from .services import create_once
                from .forms import BicicletaCrearForm
                f=BicicletaCrearForm({**self.data,"modelo":"A"});self.assertTrue(f.is_valid());create_once(f,self.key)
        self.assertFalse(SolicitudCreacion.objects.exists());self.assertEqual(Bicicleta.objects.count(),1)
    def test_noop_no_new_version(self):
        r=self.patch({"stock":5});self.assertEqual(r.status_code,200);self.assertEqual(r["ETag"],'"v1"')
        self.assertFalse(Operacion.objects.exists())
    def test_edit_duplicate_warning(self):
        Bicicleta.objects.create(**{**self.data,"modelo":"Duplicada"})
        self.assertEqual(self.patch({"modelo":"Duplicada"}).status_code,409)
        self.assertEqual(self.patch({"modelo":"Duplicada"},HTTP_X_CONFIRM_DUPLICATE="1").status_code,200)
    def test_stale_comparison_payload(self):
        self.patch({"stock":6})
        r=self.patch({"stock":8});self.assertEqual(r.status_code,412);self.assertEqual(r.json()["actual"]["stock"],6)
    def test_native_idempotency(self):
        body={**self.data,"modelo":"Web","operation_key":self.key}
        self.assertEqual(self.client.post("/bicicletas/nueva/",body).status_code,302)
        self.assertEqual(self.client.post("/bicicletas/nueva/",body).status_code,302)
        self.assertEqual(Bicicleta.objects.filter(modelo="Web").count(),1)
    def test_native_conflict_preserves_values(self):
        self.patch({"stock":6})
        r=self.client.post(f"/bicicletas/{self.b.pk}/editar/",{**self.data,"stock":9,"version":1})
        self.assertEqual(r.status_code,409);self.assertEqual(str(r.context["form"]["stock"].value()),"9")
        self.assertTrue(any(x["campo"]=="Stock" for x in r.context["comparison"]))
    def test_duplicate_json_keys(self):
        r=self.client.patch(self.url,'{"stock":6,"stock":7}',content_type="application/json",HTTP_IF_MATCH='"v1"')
        self.assertEqual(r.status_code,400)
    def test_nonfinite_json(self):
        self.assertEqual(self.client.patch(self.url,'{"stock":NaN}',content_type="application/json",HTTP_IF_MATCH='"v1"').status_code,400)
    def test_advanced_filters(self):
        Bicicleta.objects.create(**{**self.data,"modelo":"Otro","aro":"27.5","precio":200000})
        r=self.client.get("/bicicletas/",{"marca":"Trek","aro":"29","precio_min":90000,"precio_max":120000,"color":"negro"})
        self.assertEqual(r.context["page"].paginator.count,1);self.assertEqual(r.context["summary"]["units"],5)
        self.assertEqual(r.context["summary"]["value"],500000)
    def test_sizes_and_cards(self):
        r=self.client.get("/bicicletas/",{"size":25,"vista":"tarjetas"});self.assertEqual(r.context["page"].paginator.per_page,25);self.assertContains(r,"catalog-card")
        self.assertEqual(self.client.get("/bicicletas/",{"size":"900000"}).context["size"],10)
    def test_safe_return_and_filters(self):
        path="/bicicletas/?q=Trek&page=1"
        r=self.client.post(f"/bicicletas/{self.b.pk}/editar/",{**self.data,"version":1,"next":path})
        self.assertEqual(r.url,path)
        for bad in ("https://evil.example/","//evil.example/","/otra/","/bicicletas/\\evil"):
            r=self.client.post(f"/bicicletas/{self.b.pk}/editar/",{**self.data,"version":1,"next":bad})
            self.assertEqual(r.url,"/bicicletas/")
    def test_copy_resets_stock(self):
        r=self.client.get("/bicicletas/nueva/",{"copiar":self.b.pk})
        self.assertEqual(r.context["form"].initial["stock"],0);self.assertEqual(r.context["form"].initial["marca"],"Trek")
        self.assertEqual(Bicicleta.objects.count(),1)
    def test_selected_export(self):
        other=Bicicleta.objects.create(**{**self.data,"modelo":"Otro"})
        r=self.client.get("/bicicletas/exportar/",{"selected":"1","id":[self.b.pk]})
        text=b"".join(r.streaming_content).decode("utf-8-sig")
        self.assertIn("R3",text);self.assertNotIn("Otro",text)
        r=self.client.get("/bicicletas/exportar/",{"selected":"1"})
        self.assertEqual(len(b"".join(r.streaming_content).splitlines()),1)
    def test_history_comparison_only_changes(self):
        self.patch({"stock":8})
        r=self.client.get("/historial/",{"ref":self.b.pk,"q":"Trek"})
        self.assertEqual(r.context["page"].object_list[0].cambios,[{"campo":"Stock","antes":5,"despues":8}])
    def test_diagnostic_no_false_sql_pass(self):
        from django.db import connection
        r=self.client.get("/diagnostico/")
        self.assertEqual(r.status_code,200)
        if connection.vendor=="sqlite":
            self.assertFalse(r.context["ready"]);self.assertContains(r,"SQLite únicamente para auditoría")
    def test_select_100_ids(self):
        rows=Bicicleta.objects.bulk_create([Bicicleta(**{**self.data,"modelo":f"Lote {i}"}) for i in range(99)])
        ids=[self.b.pk]+[b.pk for b in rows]
        r=self.client.get("/bicicletas/exportar/",{"selected":"1","id":ids})
        self.assertEqual(r.status_code,200)
        self.assertEqual(len(b"".join(r.streaming_content).splitlines()),101)
