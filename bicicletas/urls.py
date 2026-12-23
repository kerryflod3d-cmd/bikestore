from django.urls import path
from . import views,api
app_name="bicicletas"
urlpatterns=[
    path("",views.inicio,name="inicio"),
    path("bicicletas/",views.listar,name="listar"),
    path("bicicletas/nueva/",views.crear,name="crear"),
    path("bicicletas/<int:pk>/",views.detalle,name="detalle"),
    path("bicicletas/<int:pk>/editar/",views.editar,name="editar"),
    path("bicicletas/<int:pk>/eliminar/",views.eliminar,name="eliminar"),
    path("historial/",views.historial,name="historial"),
    path("bicicletas/exportar/",views.exportar,name="exportar"),
    path("diagnostico/",views.diagnostico_web,name="diagnostico"),
    path("integracion/",views.documentacion,name="documentacion"),
    path("api/bicicletas/",api.coleccion,name="api_coleccion"),
    path("api/bicicletas/<int:pk>/",api.recurso,name="api_detalle"),
]
