"""Escrituras centralizadas, atomicidad y control optimista de concurrencia."""
from django.db import transaction
from django.db.models import F
from .models import Bicicleta, Operacion, SolicitudCreacion
import hashlib, json, uuid
from .forms import BicicletaCrearForm

CAMPOS=tuple(BicicletaCrearForm.Meta.fields)
class Conflict(Exception): pass
class Duplicate(Exception): pass
class IdempotencyConflict(Exception): pass
class InvalidKey(Exception): pass

def snapshot(b):
    return {"id":b.pk,**{k:getattr(b,k) for k in CAMPOS if k!="precio"},
            "precio":int(b.precio),"version":b.version,"fecha_registro":b.fecha_registro.isoformat()}

def log(b,accion,antes,despues,origen):
    Operacion.objects.create(referencia=b.pk,nombre=str(b),accion=accion,antes=antes,despues=despues,origen=origen)

def buscar_duplicado(data, pk=None):
    qs=Bicicleta.objects.filter(**{k+"__iexact":data[k] for k in ("marca","modelo","tipo","aro","color")})
    if pk is not None: qs=qs.exclude(pk=pk)
    return qs.exists()

@transaction.atomic
def create_record(form,confirmed=False,origen="web"):
    if not confirmed and buscar_duplicado(form.cleaned_data):
        raise Duplicate("Ya existe una referencia con la misma marca, modelo, categoría, aro y color.")
    b=form.save()
    log(b,"crear",{},snapshot(b),origen)
    return b

@transaction.atomic
def create_once(form, key=None, confirmed=False, origen="web"):
    if not key:
        return snapshot(create_record(form, confirmed, origen)), False
    try:
        key = uuid.UUID(str(key))
    except (TypeError, ValueError, AttributeError):
        raise InvalidKey("La clave de operación debe ser un UUID válido.")
    payload = {k: form.cleaned_data[k] for k in CAMPOS}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()
    request, created = SolicitudCreacion.objects.get_or_create(clave=key, defaults={"huella": digest})
    if not created:
        if request.huella != digest:
            raise IdempotencyConflict("Esta clave corresponde a otro registro. Inicia una nueva operación.")
        return request.respuesta, True
    b = create_record(form, confirmed, origen)
    request.respuesta = snapshot(b)
    request.save(update_fields=["respuesta"])
    return request.respuesta, False

def verify_version(b, expected):
    if str(expected)!=str(b.version):
        raise Conflict("La referencia cambió desde que abriste esta pantalla. Recarga los datos antes de continuar.")

@transaction.atomic
def update_record(form,expected,origen="web",confirmed=False):
    current=Bicicleta.objects.select_for_update().filter(pk=form.instance.pk).first()
    if not current: raise Conflict("La referencia ya no existe.")
    verify_version(current,expected)
    before=snapshot(current)
    data={k:form.cleaned_data[k] for k in CAMPOS}
    if all(getattr(current,k)==data[k] for k in CAMPOS):
        return current
    identity=("marca","modelo","tipo","aro","color")
    if any(getattr(current,k)!=data[k] for k in identity) and not confirmed and buscar_duplicado(data,pk=current.pk):
        raise Duplicate("Otra referencia ya tiene estas características.")
    if not Bicicleta.objects.filter(pk=current.pk,version=current.version).update(**data,version=F("version")+1):
        raise Conflict("La referencia fue modificada por otra operación.")
    current.refresh_from_db()
    log(current,"editar",before,snapshot(current),origen)
    return current

@transaction.atomic
def delete_record(pk,expected,origen="web"):
    b=Bicicleta.objects.select_for_update().filter(pk=pk).first()
    if not b: raise Conflict("La referencia ya no existe.")
    verify_version(b,expected)
    before=snapshot(b)
    log(b,"eliminar",before,{},origen)
    count,_=Bicicleta.objects.filter(pk=pk,version=b.version).delete()
    if count!=1: raise Conflict("La referencia fue modificada por otra operación.")
    return before["marca"]+" "+before["modelo"]
