from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count, F, DecimalField, ExpressionWrapper
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from urllib.parse import urlsplit
from uuid import uuid4
from django.db import connection, DatabaseError
from django.db.migrations.executor import MigrationExecutor
from django.conf import settings
from django import get_version
from django.views.decorators.http import require_safe, require_http_methods
from .forms import BicicletaCrearForm, BicicletaEditarForm
from .models import Bicicleta, Operacion
from .services import create_once, update_record, delete_record, Conflict, Duplicate, InvalidKey, IdempotencyConflict, CAMPOS

ORDENES = {"marca":("marca","modelo","pk"),"recientes":("-fecha_registro","-pk"),
           "precio_asc":("precio","pk"),"precio_desc":("-precio","pk"),"stock":("stock","pk"),"stock_desc":("-stock","pk"),"marca_desc":("-marca","-modelo","pk")}
ESTADOS = {"normal":"Stock suficiente","disponible":"Con existencias","bajo":"Stock bajo","agotado":"Sin stock","reponer":"Necesita reposición"}

def filtros(params):
    """Filtros permitidos, parámetros acotados y orden determinista."""
    def txt(k): return params.get(k,"").strip()[:100]
    q,tipo,estado,orden=txt("q"),txt("tipo"),txt("estado"),txt("orden") or "marca"
    marca,color,aro=txt("marca"),txt("color"),txt("aro")
    if tipo not in dict(Bicicleta.TIPOS): tipo=""
    if aro not in dict(Bicicleta.AROS): aro=""
    if estado not in ESTADOS: estado=""
    if orden not in ORDENES: orden="marca"
    def price(k):
        v=txt(k)
        return int(v) if v.isascii() and v.isdigit() and len(v)<=10 and 1<=int(v)<=Bicicleta.MAX_PRECIO else None
    mínimo,máximo=price("precio_min"),price("precio_max")
    qs=Bicicleta.objects.all()
    if q: qs=qs.filter(Q(marca__icontains=q)|Q(modelo__icontains=q)|Q(color__icontains=q))
    if tipo: qs=qs.filter(tipo=tipo)
    if marca: qs=qs.filter(marca__iexact=marca)
    if color: qs=qs.filter(color__icontains=color)
    if aro: qs=qs.filter(aro=aro)
    if mínimo is not None: qs=qs.filter(precio__gte=mínimo)
    if máximo is not None: qs=qs.filter(precio__lte=máximo)
    if estado=="agotado": qs=qs.filter(stock=0)
    elif estado=="reponer": qs=qs.filter(stock__lte=3)
    elif estado=="bajo": qs=qs.filter(stock__range=(1,3))
    elif estado=="disponible": qs=qs.filter(stock__gte=1)
    elif estado=="normal": qs=qs.filter(stock__gte=4)
    return qs.order_by(*ORDENES[orden]), {"buscar":q,"tipo":tipo,"estado":estado,"orden":orden,
        "marca":marca,"color":color,"aro":aro,"precio_min":mínimo,"precio_max":máximo}

def return_url(request):
    fallback=reverse("bicicletas:listar")
    candidate=request.POST.get("next") if request.method=="POST" else request.GET.get("next")
    if not candidate or len(candidate)>2000 or any(ord(c)<32 for c in candidate) or "\\" in candidate:
        return fallback
    try: parsed=urlsplit(candidate)
    except ValueError: return fallback
    if parsed.scheme or parsed.netloc or parsed.fragment or parsed.path!=fallback: return fallback
    return candidate

def page_size(params):
    raw=params.get("size","10")
    return int(raw) if raw in ("10","25","50","100") else 10

@require_safe
def inicio(request):
    qs = Bicicleta.objects.all()
    valor = ExpressionWrapper(F("precio")*F("stock"), output_field=DecimalField(max_digits=25, decimal_places=0))
    summary = qs.aggregate(total_referencias=Count("pk"),total_stock=Sum("stock"),
        sin_stock=Count("pk", filter=Q(stock=0)), bajo=Count("pk",filter=Q(stock__range=(1,3))),
        valor_stock=Sum(valor))
    summary["total_stock"] = summary["total_stock"] or 0
    summary["valor_stock"] = summary["valor_stock"] or 0
    by_type = dict(qs.values_list("tipo").annotate(n=Count("pk")))
    total = summary["total_referencias"]
    categorias = [{"codigo":k,"nombre":v,"cantidad":by_type.get(k,0),
                   "porcentaje":round(by_type.get(k,0)*100/total) if total else 0} for k,v in Bicicleta.TIPOS]
    return render(request, "inicio.html", {**summary,"categorias":categorias,
        "recientes":qs.order_by("-fecha_registro","-pk")[:5],
        "alertas":qs.filter(stock__lte=3).order_by("stock","marca","pk")[:5]})

@require_safe
def listar(request):
    qs, estado=filtros(request.GET)
    size=page_size(request.GET)
    page=Paginator(qs,size).get_page(request.GET.get("page"))
    vista="tarjetas" if request.GET.get("vista")=="tarjetas" else "tabla"
    query=urlencode({**{k:v for k,v in estado.items() if v not in (None,"") and k!="buscar"},
        "q":estado["buscar"],"size":size,"vista":vista})
    current=reverse("bicicletas:listar")+"?"+query+"&page="+str(page.number)
    value=ExpressionWrapper(F("precio")*F("stock"),output_field=DecimalField(max_digits=25,decimal_places=0))
    summary=qs.aggregate(units=Sum("stock"),value=Sum(value))
    sort_links={k:urlencode({**dict(request.GET.items()),"orden":k,"page":1}) for k in ORDENES}
    return render(request,"listar.html",{**estado,"bicicletas":page.object_list,"page":page,"size":size,
        "tipos":Bicicleta.TIPOS,"aros":Bicicleta.AROS,"estados":ESTADOS.items(),"query":query,
        "return_to":current,"return_encoded":urlencode({"next":current}),"vista":vista,"sizes":[10,25,50,100],
        "marcas":Bicicleta.objects.order_by("marca").values_list("marca",flat=True).distinct(),
        "summary":summary,"sort_links":sort_links,"marca_sort":sort_links["marca_desc" if estado["orden"]=="marca" else "marca"],
        "price_sort":sort_links["precio_desc" if estado["orden"]=="precio_asc" else "precio_asc"],
        "stock_sort":sort_links["stock_desc" if estado["orden"]=="stock" else "stock"]})

@require_http_methods(["GET","HEAD","POST"])
def crear(request):
    initial={}
    copied=request.GET.get("copiar","")
    if request.method!="POST" and copied.isascii() and copied.isdigit() and len(copied)<=18:
        source=Bicicleta.objects.filter(pk=int(copied)).first()
        if source: initial={k:getattr(source,k) for k in CAMPOS};initial["stock"]=0
    form=BicicletaCrearForm(request.POST if request.method=="POST" else None,initial=initial)
    key=request.POST.get("operation_key") or str(uuid4())
    ctx={"form":form,"operation_key":key,"return_to":return_url(request),
         "marcas":Bicicleta.objects.order_by("marca").values_list("marca",flat=True).distinct(),"copied":bool(initial)}
    if request.method=="POST" and form.is_valid():
        try:
            record,replayed=create_once(form,key,confirmed=request.POST.get("confirmar_duplicado")=="1")
        except Duplicate as exc:
            return render(request,"crear.html",{**ctx,"duplicate":str(exc)},status=409)
        except (InvalidKey,IdempotencyConflict) as exc:
            return render(request,"crear.html",{**ctx,"operation_error":str(exc)},status=409)
        messages.success(request,f"{record['marca']} {record['modelo']} registrada correctamente.")
        if request.POST.get("continuar")=="1":
            return redirect(reverse("bicicletas:crear")+"?"+urlencode({"next":ctx["return_to"]}))
        return redirect(ctx["return_to"])
    return render(request,"crear.html",ctx)

def differences(current,submitted):
    return [{"campo":k.capitalize(),"actual":getattr(current,k),"propuesto":submitted.get(k)}
            for k in CAMPOS if k in submitted and str(getattr(current,k))!=str(submitted[k])]

@require_http_methods(["GET","HEAD","POST"])
def editar(request,pk):
    bici=get_object_or_404(Bicicleta,pk=pk)
    version=request.POST.get("version","") if request.method=="POST" else bici.version
    form=BicicletaEditarForm(request.POST if request.method=="POST" else None,instance=bici)
    ctx={"form":form,"bicicleta":bici,"version":version,"return_to":return_url(request),
         "marcas":Bicicleta.objects.order_by("marca").values_list("marca",flat=True).distinct()}
    if request.method=="POST" and form.is_valid():
        try:
            bici=update_record(form,version,confirmed=request.POST.get("confirmar_duplicado")=="1")
        except Duplicate as exc:
            ctx.update(bicicleta=Bicicleta.objects.get(pk=pk),duplicate=str(exc))
            return render(request,"editar.html",ctx,status=409)
        except Conflict as exc:
            current=Bicicleta.objects.filter(pk=pk).first()
            ctx.update(conflict=str(exc),comparison=differences(current,form.cleaned_data) if current else [],
                       current_version=current.version if current else None,bicicleta=current or bici)
            return render(request,"editar.html",ctx,status=409)
        messages.success(request,f"{bici} actualizada correctamente.")
        return redirect(ctx["return_to"])
    if request.method=="POST": ctx["bicicleta"]=Bicicleta.objects.filter(pk=pk).first() or bici
    return render(request,"editar.html",ctx)

@require_http_methods(["GET","HEAD","POST"])
def eliminar(request,pk):
    bici=get_object_or_404(Bicicleta,pk=pk)
    back=return_url(request)
    if request.method=="POST":
        try:
            nombre=delete_record(pk,request.POST.get("version",""))
        except Conflict as exc:
            return render(request,"eliminar.html",{"bicicleta":bici,"conflict":str(exc),"return_to":back},status=409)
        messages.success(request,f"{nombre} eliminada correctamente.")
        return redirect(back)
    return render(request,"eliminar.html",{"bicicleta":bici,"return_to":back})

@require_safe
def detalle(request,pk):
    bici=get_object_or_404(Bicicleta,pk=pk)
    return render(request,"detalle.html",{"bicicleta":bici,"return_to":return_url(request),
        "return_encoded":urlencode({"next":return_url(request)}),
        "operaciones":Operacion.objects.filter(referencia=pk)[:5]})

@require_safe
def documentacion(request):
    return render(request,"api.html")

def not_found(request, exception):
    return render(request,"error.html",{"codigo":404,"titulo":"No encontramos ese recurso","detalle":"El registro o la página puede haber sido eliminado."},status=404)

def forbidden(request, exception):
    return render(request,"error.html",{"codigo":403,"titulo":"Solicitud no autorizada","detalle":"Regresa al inventario e intenta nuevamente."},status=403)

def server_error(request):
    return render(request,"error.html",{"codigo":500,"titulo":"No se pudo completar la operación","detalle":"Intenta de nuevo. Si el error persiste, revisa el registro del servidor."},status=500)

def csrf_failure(request, reason=""):
    if request.path.startswith("/api/"):
        from django.http import JsonResponse
        return JsonResponse({"error":"Token CSRF ausente o inválido. Obtén una cookie con GET y vuelve a intentar."},status=403)
    return render(request,"error.html",{"codigo":403,"titulo":"La solicitud no pudo verificarse","detalle":"Vuelve al formulario y reintenta la operación."},status=403)

@require_safe
def historial(request):
    accion=request.GET.get("accion","")
    q=request.GET.get("q","").strip()[:100]
    ref=request.GET.get("ref","")
    qs=Operacion.objects.all()
    if accion in dict(Operacion.ACCIONES): qs=qs.filter(accion=accion)
    else: accion=""
    if q: qs=qs.filter(nombre__icontains=q)
    if ref.isascii() and ref.isdigit() and len(ref)<=18: qs=qs.filter(referencia=int(ref))
    else: ref=""
    page=Paginator(qs,15).get_page(request.GET.get("page"))
    for op in page:
        fields=[("marca","Marca"),("modelo","Modelo"),("tipo","Categoría"),("aro","Aro"),("color","Color"),("precio","Precio CLP"),("stock","Stock"),("descripcion","Descripción")]
        op.cambios=[{"campo":label,"antes":op.antes.get(k),"despues":op.despues.get(k)}
            for k,label in fields if op.antes.get(k)!=op.despues.get(k)]
    return render(request,"historial.html",{"page":page,"accion":accion,"acciones":Operacion.ACCIONES,
        "q":q,"ref":ref,"query":urlencode({"q":q,"ref":ref,"accion":accion})})

@require_safe
def diagnostico_web(request):
    checks=[("Django",get_version(),True),("Configuración local","Modo de prueba SQLite" if connection.vendor=="sqlite" else "MySQL / MariaDB",connection.vendor=="mysql")]
    try:
        connection.ensure_connection()
        if connection.vendor=="mysql":
            with connection.cursor() as cursor:
                cursor.execute("SELECT VERSION(), @@port, DATABASE()")
                version,port,db=cursor.fetchone()
            min_ok=connection.mysql_version>=((10,5,0) if connection.mysql_is_mariadb else (8,0,16))
            checks.append(("Motor y puerto",f"{version} · {port} · {db}",min_ok))
        else: checks.append(("Motor","SQLite únicamente para auditoría",False))
        executor=MigrationExecutor(connection)
        pending=executor.migration_plan(executor.loader.graph.leaf_nodes())
        checks.append(("Migraciones","Sin migraciones pendientes" if not pending else f"{len(pending)} pendientes",not pending))
        checks.append(("Inventario",f"{Bicicleta.objects.count()} referencias accesibles",True))
        checks.append(("Historial",f"{Operacion.objects.count()} operaciones accesibles",True))
    except DatabaseError:
        checks.append(("Conexión","No se pudo verificar el motor SQL.",False))
    return render(request,"diagnostico.html",{"checks":checks,"ready":all(c[2] for c in checks)})

@require_safe
def exportar(request):
    import csv
    from django.http import StreamingHttpResponse
    qs,_=filtros(request.GET)
    if request.GET.get("selected")=="1":
        ids=[int(i) for i in request.GET.getlist("id")[:100] if i.isascii() and i.isdigit() and len(i)<=18]
        qs=qs.filter(pk__in=ids)
    class Buffer:
        def write(self,value): return value
    def safe(value):
        text=str(value)
        if text.lstrip().startswith(("=","+","-","@")) or text.startswith(("\t","\r","\n")):
            return "'"+text
        return text
    def rows():
        writer=csv.writer(Buffer())
        yield "\ufeff"
        yield writer.writerow(["ID","Marca","Modelo","Categoría","Aro","Color","Precio CLP","Stock","Descripción"])
        for b in qs.iterator(chunk_size=1000):
            yield writer.writerow([b.pk,safe(b.marca),safe(b.modelo),b.get_tipo_display(),b.aro,safe(b.color),int(b.precio),b.stock,safe(b.descripcion)])
    response=StreamingHttpResponse(rows(),content_type="text/csv; charset=utf-8")
    response["Content-Disposition"]='attachment; filename="bikestore-inventario.csv"'
    return response
