from django.core.management.base import BaseCommand, CommandError
from django.db import connection, DatabaseError
from django.db.migrations.executor import MigrationExecutor
from bicicletas.models import Bicicleta

class Command(BaseCommand):
    help="Confirma el motor y versión reales, migraciones y acceso a la tabla."
    def add_arguments(self,parser):
        parser.add_argument("--preflight",action="store_true",help="Comprueba motor y conexión antes de migrar.")
    def handle(self,*args,**kwargs):
        if connection.vendor != "mysql":
            raise CommandError("El diagnóstico de entrega requiere MySQL/MariaDB, no SQLite.")
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT VERSION(), @@version_comment, DATABASE(), @@port, @@hostname, @@sql_mode")
                version,comment,db,port,host,mode = cursor.fetchone()
            self.stdout.write(f"Motor: {version} / {comment}\nBase: {db} / {host}:{port}\nModo SQL: {mode}")
            minimum = (10,5,0) if connection.mysql_is_mariadb else (8,0,16)
            if connection.mysql_version < minimum:
                raise CommandError("El motor no cumple el mínimo de BikeStore R3: MySQL 8.0.16+ o MariaDB 10.5+.")
            if kwargs.get("preflight"):
                self.stdout.write(self.style.SUCCESS("Conexión y versión compatibles.")); return
            executor = MigrationExecutor(connection)
            pending=executor.migration_plan(executor.loader.graph.leaf_nodes())
            if pending: raise CommandError("Existen migraciones pendientes. Ejecuta migrate.")
            self.stdout.write(self.style.SUCCESS(f"Conexión y migraciones OK. Referencias: {Bicicleta.objects.count()}"))
        except DatabaseError as exc:
            raise CommandError("No se pudo acceder a MySQL/MariaDB. Revisa motor, versión, puerto y credenciales.") from exc
