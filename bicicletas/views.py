from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .decorators import sesion_requerida
from .forms import BicicletaCrearForm, BicicletaEditarForm
from .models import Bicicleta
from .validators import MENSAJE_DUPLICADO


def guardar_formulario(form):
    try:
        with transaction.atomic():
            form.save()
        return True
    except IntegrityError as exc:
        if exc.args and exc.args[0] == 1062:
            form.add_error(None, MENSAJE_DUPLICADO)
            return False
        raise


@sesion_requerida
@require_http_methods(["GET"])
def inicio(request):
    bicicletas = Bicicleta.objects.all()
    contexto = {
        "total_referencias": bicicletas.count(),
        # Si no hay bicicletas, Sum devuelve None en lugar de cero.
        "total_stock": bicicletas.aggregate(total=Sum("stock"))["total"] or 0,
        "sin_stock": bicicletas.filter(stock=0).count(),
        "recientes": bicicletas.order_by("-fecha_registro", "-pk")[:5],
    }
    return render(request, "inicio.html", contexto)


@sesion_requerida
@require_http_methods(["GET"])
def listar(request):
    bicicletas = Bicicleta.objects.all()
    # Los filtros se combinan sobre el QuerySet antes de consultar el inventario.
    buscar = request.GET.get("q", "").strip()
    tipo = request.GET.get("tipo", "")
    if buscar:
        bicicletas = bicicletas.filter(Q(marca__icontains=buscar) | Q(modelo__icontains=buscar))
    if tipo in dict(Bicicleta.TIPOS):
        bicicletas = bicicletas.filter(tipo=tipo)
    else:
        tipo = ""
    return render(request, "listar.html", {
        "bicicletas": bicicletas, "buscar": buscar, "tipo": tipo, "tipos": Bicicleta.TIPOS,
    })


@sesion_requerida
@require_http_methods(["GET", "POST"])
def crear(request):
    if request.method == "POST":
        form = BicicletaCrearForm(request.POST)
        # Solo se persisten datos que superan las validaciones del formulario.
        if form.is_valid() and guardar_formulario(form):
            messages.success(request, "Bicicleta registrada correctamente.")
            return redirect("bicicletas:listar")
    else:
        form = BicicletaCrearForm()
    return render(request, "crear.html", {"form": form})


@sesion_requerida
@require_http_methods(["GET", "POST"])
def editar(request, pk):
    bicicleta = get_object_or_404(Bicicleta, pk=pk)
    if request.method == "POST":
        # instance permite actualizar la bicicleta existente en vez de crear otra.
        form = BicicletaEditarForm(request.POST, instance=bicicleta)
        if form.is_valid() and guardar_formulario(form):
            messages.success(request, "Bicicleta actualizada correctamente.")
            return redirect("bicicletas:listar")
    else:
        form = BicicletaEditarForm(instance=bicicleta)
    return render(request, "editar.html", {"form": form, "bicicleta": bicicleta})


@sesion_requerida
@require_http_methods(["GET", "POST"])
def eliminar(request, pk):
    bicicleta = get_object_or_404(Bicicleta, pk=pk)
    # GET muestra la confirmación; solo POST elimina el registro.
    if request.method == "POST":
        bicicleta.delete()
        messages.success(request, "Bicicleta eliminada correctamente.")
        return redirect("bicicletas:listar")
    return render(request, "eliminar.html", {"bicicleta": bicicleta})
