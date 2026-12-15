"""Optional sample inventory; run only if desired, from Django shell.
Does not overwrite or delete existing records. All models are fictional.
"""
from bicicletas.models import Bicicleta
from django.db import transaction
rows = [
    ('Apex','Gravel X1','ruta','28','Carbono',1199990,4),
    ('Apex','Trail 29','mtb','29','Verde bosque',749990,7),
    ('Velo','City R3','urbana','28','Arena',369990,12),
    ('Velo','Volt Urban','electrica','28','Grafito',1499990,3),
    ('Orbit','Freestyle 20','bmx','20','Negro',249990,5),
    ('Orbit','Mini 16','infantil','16','Azul',169990,0),
]
created=0
with transaction.atomic():
    for brand,model,kind,wheel,color,price,stock in rows:
        _, new = Bicicleta.objects.get_or_create(marca=brand,modelo=model,defaults={
            'tipo':kind,'aro':wheel,'color':color,'precio':price,'stock':stock,
            'descripcion':'Registro ficticio para demostración académica EVA04.'})
        created+=int(new)
print(f'Demostración: {created} registros nuevos. Registros previos intactos.')
