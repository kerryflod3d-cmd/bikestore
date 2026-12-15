from functools import wraps

from django.contrib.auth import logout
from django.contrib.auth.views import redirect_to_login
from django.utils import timezone
from django.urls import reverse
from django.views.decorators.cache import never_cache

from .models import SesionUsuario


def sesion_requerida(view):
    """Comprueba usuario, registro de sesión, expiración y revocación."""
    # Conserva el nombre y los metadatos de la vista original.
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        # Comprueba identidad, clave de sesión y vigencia en cada acceso protegido.
        registro = None
        if request.user.is_authenticated and request.session.session_key:
            registro = SesionUsuario.objects.filter(
                usuario=request.user,
                session_key=request.session.session_key,
                revocada__isnull=True,
                expira__gt=timezone.now(),
            ).first()
        # Una sesión inválida se descarta y el usuario vuelve al login.
        if registro is None:
            if request.user.is_authenticated:
                logout(request)
            return redirect_to_login(request.get_full_path(), reverse("bicicletas:login"))
        # Las vistas reutilizan el registro ya validado, sin repetir la consulta.
        request.sesion_bikestore = registro
        return view(request, *args, **kwargs)
    return never_cache(wrapper)
