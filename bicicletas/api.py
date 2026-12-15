from rest_framework import generics, status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Bicicleta
from .serializers import BicicletaSerializer


# El acceso inicial permite credenciales sin token; la respuesta no se debe almacenar en caché.
class LoginAPI(ObtainAuthToken):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        response["Cache-Control"] = "no-store"
        return response


class LogoutAPI(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Eliminar el token impide reutilizarlo en futuras solicitudes.
        request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# DRF implementa GET y POST mediante el serializador y el modelo.
class BicicletaListaAPI(generics.ListCreateAPIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    queryset = Bicicleta.objects.all()
    serializer_class = BicicletaSerializer


# GET, PUT y DELETE operan sobre el identificador de una bicicleta.
class BicicletaDetalleAPI(generics.RetrieveUpdateDestroyAPIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    queryset = Bicicleta.objects.all()
    serializer_class = BicicletaSerializer
    # PUT exige una actualización completa; PATCH queda fuera del contrato.
    http_method_names = ["get", "put", "delete", "head", "options"]
