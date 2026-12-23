from django.db import OperationalError, InterfaceError
from django.http import JsonResponse
from django.shortcuts import render
import logging

log = logging.getLogger(__name__)
class DatabaseUnavailableMiddleware:
    """Las fallas de conexión no exponen datos internos ni cambian de motor."""
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        return self.get_response(request)
    def process_exception(self, request, exception):
        if not isinstance(exception, (OperationalError, InterfaceError)):
            return None
        log.exception("Error de acceso a la base de datos")
        if request.path.startswith("/api/"):
            return JsonResponse({"error": "Base de datos no disponible. Reintenta cuando se restablezca la conexión."}, status=503)
        return render(request, "error.html", {"codigo":503,"titulo":"No podemos conectar con la base de datos","detalle":"Verifica que MySQL o MariaDB esté iniciado y vuelve a intentarlo."}, status=503)
