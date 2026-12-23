"""API JSON sin login, de uso local. Middleware CSRF protege todas las escrituras."""
import json
from django.contrib import messages
from django.core.exceptions import RequestDataTooBig
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse, HttpResponse
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie
from .forms import BicicletaCrearForm, BicicletaEditarForm
from .models import Bicicleta
from .views import filtros
from .services import snapshot, create_once, update_record, delete_record, Conflict, Duplicate, InvalidKey, IdempotencyConflict

CAMPOS = tuple(BicicletaCrearForm.Meta.fields)

def serialize(b):
    return snapshot(b)

def tagged(b,status=200):
    response=JsonResponse(serialize(b),status=status)
    response["ETag"]=f'"v{b.version}"'
    return response

def response_error(message, status=400, **kwargs):
    return JsonResponse({"error":message,**kwargs},status=status)

def allowed(methods):
    return HttpResponse(status=204, headers={"Allow":", ".join(methods)})

def data_json(request):
    if request.content_type != "application/json":
        return None,response_error("Usa Content-Type: application/json.",415)
    def unique_pairs(pairs):
        out={}
        for k,v in pairs:
            if k in out: raise ValueError("Clave JSON repetida.")
            out[k]=v
        return out
    def invalid_constant(v): raise ValueError("Número no finito.")
    try:
        data=json.loads(request.body,object_pairs_hook=unique_pairs,parse_constant=invalid_constant)
    except RequestDataTooBig:
        return None,response_error("La solicitud supera el tamaño permitido.",413)
    except (ValueError, UnicodeError, RecursionError):
        return None,response_error("JSON inválido.")
    if not isinstance(data,dict):
        return None,response_error("El cuerpo debe ser un objeto JSON.")
    errores={}
    for k,v in data.items():
        if k not in CAMPOS: errores[k]=["Campo no admitido."]
        elif k in ("precio","stock"):
            if isinstance(v,bool) or not isinstance(v,(int,str)): errores[k]=["Ingresa un número entero."]
        elif not isinstance(v,str): errores[k]=["Ingresa texto."]
    if errores: return None,response_error("Revisa los campos.",campos=errores)
    return data,None

def save_form(form, status, request, expected=None):
    if not form.is_valid():
        return response_error("Revisa los campos.",campos={k:[e["message"] for e in v] for k,v in form.errors.get_json_data().items()})
    try:
        confirmed=request.headers.get("X-Confirm-Duplicate")=="1"
        if status==201:
            record,replayed=create_once(form,request.headers.get("Idempotency-Key"),confirmed,origen="api")
        else:
            record=snapshot(update_record(form,expected,origen="api",confirmed=confirmed))
            replayed=False
    except Duplicate as exc:
        return response_error(str(exc),409,duplicado=True)
    except InvalidKey as exc:
        return response_error(str(exc),400)
    except IdempotencyConflict as exc:
        return response_error(str(exc),409)
    except Conflict as exc:
        return response_error(str(exc),412)
    if request.headers.get("X-BikeStore-UI")=="1":
        messages.success(request,f"{record['marca']} {record['modelo']} {'registrada' if status==201 else 'actualizada'} correctamente.")
    response=JsonResponse(record,status=status)
    response["ETag"]=f'"v{record["version"]}"'
    if status==201: response["Location"]=reverse("bicicletas:api_detalle",args=[record["id"]])
    if replayed: response["Idempotency-Replayed"]="true"
    return response

@ensure_csrf_cookie
def coleccion(request):
    methods=["GET","HEAD","POST","OPTIONS"]
    if request.method=="OPTIONS": return allowed(methods)
    if request.method in ("GET","HEAD"):
        qs,_=filtros(request.GET)
        page=Paginator(qs,50).get_page(request.GET.get("page"))
        return JsonResponse({"count":page.paginator.count,"page":page.number,"pages":page.paginator.num_pages,"results":[serialize(b) for b in page]})
    if request.method!="POST":
        return method_error(methods)
    data,error=data_json(request)
    if error is not None: return error
    return save_form(BicicletaCrearForm(data),201,request)

def method_error(methods):
    response=response_error("Método no permitido.",405)
    response["Allow"]=", ".join(methods)
    return response

@ensure_csrf_cookie
def recurso(request,pk):
    methods=["GET","HEAD","PUT","PATCH","DELETE","OPTIONS"]
    if request.method=="OPTIONS": return allowed(methods)
    if request.method not in methods: return method_error(methods)
    if request.method in ("GET","HEAD"):
        b=Bicicleta.objects.filter(pk=pk).first()
        return tagged(b) if b else response_error("Bicicleta no encontrada.",404)
    with transaction.atomic():
        b=Bicicleta.objects.select_for_update().filter(pk=pk).first()
        if not b: return response_error("Bicicleta no encontrada.",404)
        tag=request.headers.get("If-Match")
        if not tag: return response_error("Se requiere If-Match con el ETag de la referencia.",428)
        if tag!=f'"v{b.version}"': return response_error("La referencia cambió. Compara los datos antes de volver a guardar.",412,actual=serialize(b))
        expected=b.version
        if request.method=="DELETE":
            try:
                nombre=delete_record(pk,expected,origen="api")
            except Conflict as exc:
                return response_error(str(exc),412)
            if request.headers.get("X-BikeStore-UI")=="1": messages.success(request,f"{nombre} eliminada correctamente.")
            return HttpResponse(status=204)
        data,error=data_json(request)
        if error is not None: return error
        if request.method=="PATCH":
            if not data: return response_error("Envía al menos un campo.")
            data={**{k:getattr(b,k) for k in CAMPOS},**data}
        else:
            missing=set(CAMPOS)-data.keys()
            if missing: return response_error("PUT requiere todos los campos.",campos={k:["Campo requerido para reemplazo completo."] for k in sorted(missing)})
        return save_form(BicicletaEditarForm(data,instance=b),200,request,expected)
