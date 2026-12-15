from django.urls import path
from . import views, auth_views, api

app_name = "bicicletas"

urlpatterns = [
    # Autenticación y gestión de sesiones web.
    path("login/", auth_views.iniciar_sesion, name="login"),
    path("logout/", auth_views.cerrar_sesion, name="logout"),
    path("sesiones/", auth_views.sesiones, name="sesiones"),
    path("sesiones/<int:pk>/revocar/", auth_views.revocar_sesion, name="revocar_sesion"),
    # Contrato REST protegido mediante TokenAuthentication.
    path("api/login/", api.LoginAPI.as_view(), name="api_login"),
    path("api/logout/", api.LogoutAPI.as_view(), name="api_logout"),
    path("api/bicicletas/", api.BicicletaListaAPI.as_view(), name="api_lista"),
    path("api/bicicletas/<int:pk>/", api.BicicletaDetalleAPI.as_view(), name="api_detalle"),
    # Pantallas del inventario y operaciones CRUD.
    path("", views.inicio, name="inicio"),
    path("bicicletas/", views.listar, name="listar"),
    path("bicicletas/nueva/", views.crear, name="crear"),
    path("bicicletas/<int:pk>/editar/", views.editar, name="editar"),
    path("bicicletas/<int:pk>/eliminar/", views.eliminar, name="eliminar"),
]
