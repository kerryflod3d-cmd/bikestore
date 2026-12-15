from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.sessions.models import Session
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST
from rest_framework.authtoken.models import Token

from .decorators import sesion_requerida
from .models import SesionUsuario


@never_cache
@require_http_methods(["GET", "POST"])
def iniciar_sesion(request):
    destino = request.POST.get("next") or request.GET.get("next", "")
    if not url_has_allowed_host_and_scheme(destino, {request.get_host()}, require_https=request.is_secure()):
        destino = ""
    if request.user.is_authenticated:
        activa = SesionUsuario.objects.filter(usuario=request.user, session_key=request.session.session_key,
                    revocada__isnull=True, expira__gt=timezone.now()).exists()
        if activa:
            return redirect(destino or "bicicletas:inicio")
        logout(request)
    form = AuthenticationForm(request, data=request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        usuario = form.get_user()
        with transaction.atomic():
            login(request, usuario)
            vence = timezone.now() + timedelta(seconds=settings.SESSION_COOKIE_AGE)
            request.session.set_expiry(vence)
            request.session.save()
            SesionUsuario.objects.create(usuario=usuario, session_key=request.session.session_key, expira=vence)
            Token.objects.get_or_create(user=usuario)
        return redirect(destino or "bicicletas:inicio")
    return render(request, "login.html", {"form": form, "next": destino})


@never_cache
@require_POST
@sesion_requerida
def cerrar_sesion(request):
    with transaction.atomic():
        registro = request.sesion_bikestore
        registro.revocada = timezone.now()
        registro.save(update_fields=["revocada"])
        Token.objects.filter(user=request.user).delete()
        logout(request)
    return redirect("bicicletas:login")


@never_cache
@sesion_requerida
@require_http_methods(["GET"])
def sesiones(request):
    registros = list(SesionUsuario.objects.filter(usuario=request.user))
    vigentes = set(Session.objects.filter(session_key__in=[r.session_key for r in registros],
                   expire_date__gt=timezone.now()).values_list("session_key", flat=True))
    ahora = timezone.now()
    for registro in registros:
        registro.actual = registro.pk == request.sesion_bikestore.pk
        registro.activa = registro.revocada is None and registro.expira > ahora and registro.session_key in vigentes
        registro.estado = "Revocada" if registro.revocada else "Activa" if registro.activa else "Expirada o cerrada"
    return render(request, "sesiones.html", {"sesiones": registros})


@never_cache
@require_POST
@sesion_requerida
def revocar_sesion(request, pk):
    registro = get_object_or_404(SesionUsuario, pk=pk, usuario=request.user)
    if registro.pk == request.sesion_bikestore.pk:
        return cerrar_sesion(request)
    with transaction.atomic():
        SesionUsuario.objects.filter(pk=registro.pk, revocada__isnull=True).update(revocada=timezone.now())
        Session.objects.filter(session_key=registro.session_key).delete()
    messages.success(request, "Sesión invalidada correctamente.")
    return redirect("bicicletas:sesiones")
