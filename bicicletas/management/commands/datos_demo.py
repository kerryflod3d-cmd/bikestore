from django.core.management.base import BaseCommand
from django.db import transaction
from bicicletas.models import Bicicleta
from bicicletas.services import log, snapshot

# Datos ficticios, exclusivamente para demostrar la aplicación.
DATOS = [
 ("Trek","Marlin 5","mtb","29","Negro mate",399990,8),
 ("Specialized","Rockhopper","mtb","29","Gris",599990,2),
 ("Giant","Talon 2","mtb","27.5","Azul",489990,5),
 ("Oxford","Orion","urbana","28","Blanco",259990,12),
 ("Bianchi","C-Sport 2","urbana","28","Celeste",439990,4),
 ("Scott","Speedster 40","ruta","28","Negro",859990,3),
 ("Cannondale","CAAD Optimo","ruta","28","Rojo",1299990,0),
 ("GT","Mach One","bmx","20","Verde",209990,6),
 ("Merida","eBig Nine","electrica","29","Grafito",2499990,2),
 ("Cube","Kathmandu Hybrid","electrica","28","Negro",2999990,0),
 ("Oxford","Mini Kids","infantil","16","Rosa",109990,9),
 ("Trek","Precaliber 20","infantil","20","Naranja",229990,7),
 ("Giant","Escape 3","urbana","28","Verde oliva",369990,11),
 ("Scott","Aspect 950","mtb","29","Azul",529990,5),
]

class Command(BaseCommand):
    help = "Agrega datos ficticios de demostración, solo a un inventario vacío."
    @transaction.atomic
    def handle(self,*args,**options):
        if Bicicleta.objects.exists():
            self.stdout.write(self.style.WARNING("Inventario no vacío. No se modificó ningún dato."))
            return
        for marca,modelo,tipo,aro,color,precio,stock in DATOS:
            b=Bicicleta(marca=marca,modelo=modelo,tipo=tipo,aro=aro,color=color,precio=precio,stock=stock,
                        descripcion="Referencia de demostración con valores ficticios.")
            b.full_clean()
            b.save()
            log(b,'crear',{},snapshot(b),'demo')
        self.stdout.write(self.style.SUCCESS(f"{len(DATOS)} referencias ficticias registradas."))
