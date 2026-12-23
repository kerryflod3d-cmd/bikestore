from django.urls import include, path
urlpatterns = [path("", include("bicicletas.urls"))]
handler404 = "bicicletas.views.not_found"
handler403 = "bicicletas.views.forbidden"
handler500 = "bicicletas.views.server_error"
