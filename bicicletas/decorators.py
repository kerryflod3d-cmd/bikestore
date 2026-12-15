from functools import wraps

from django.contrib.auth import logout
from django.contrib.auth.views import redirect_to_login
from django.utils import timezone
from django.urls import reverse
from django.views.decorators.cache import never_cache

from .models import SesionUsuario


def sesion_requerida(view):
    """Comprueba usuario, registro de sesión, expiración y revocación."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        registro = None
        if request.user.is_authenticated and request.session.session_key:
            registro = SesionUsuario.objects.filter(
                usuario=request.user,
                session_key=request.session.session_key,
                revocada__isnull=True,
                expira__gt=timezone.now(),
            ).first()
        if registro is None:
            if request.user.is_authenticated:
                logout(request)
            return redirect_to_login(request.get_full_path(), reverse("bicicletas:login"))
        request.sesion_bikestore = registro
        return view(request, *args, **kwargs)
    return never_cache(wrapper)
