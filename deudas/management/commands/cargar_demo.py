from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from deudas.models import Ingreso, Gasto, Deuda

INGRESOS = [
    ("Sueldo", 700000, Ingreso.FIJO),
    ("Horas extra", 200000, Ingreso.VARIABLE),
]

GASTOS = [  # (descripción, monto, categoría, tipo)
    ("Luz, agua, internet", 60000, "SERVICIOS", Gasto.FIJO),
    ("Locomoción", 60000, "TRANSPORTE", Gasto.FIJO),
    ("Arriendo", 350000, "VIVIENDA", Gasto.FIJO),
    ("Supermercado", 80000, "ALIMENTACION", Gasto.VARIABLE),
    ("Salud", 20000, "SALUD", Gasto.VARIABLE),
]

DEUDAS = [  # (nombre, saldo, tasa %, mínimo, cuota pactada, cuotas restantes, cuota fija, día de vencimiento)
    ("Casa comercial A", 60000, "2.00", 8000, 25000, 3, False, 5),
    ("Casa comercial B", 580000, "3.40", 32000, 139000, 12, False, 5),
    ("Crédito de consumo", 2400000, "1.90", 119998, 120000, 26, True, 15),
    ("Línea de crédito", 400000, "2.80", 20000, None, None, False, 25),
]

class Command(BaseCommand):
    help = "Carga los datos de demostración en la cuenta del usuario indicado."

    def add_arguments(self, parser):
        parser.add_argument("usuario", help="Nombre de usuario que recibirá los datos")
        parser.add_argument(
            "--reemplazar", action="store_true",
            help="Borra antes los datos actuales de ese usuario y carga la demostración",
        )

    @transaction.atomic
    def handle(self, *args, **opciones):
        User = get_user_model()
        try:
            usuario = User.objects.get(username=opciones["usuario"])
        except User.DoesNotExist:
            raise CommandError(f"No existe el usuario '{opciones['usuario']}'.")

        tiene_datos = any(
            m.objects.filter(usuario=usuario).exists() for m in (Deuda, Gasto, Ingreso)
        )
        if tiene_datos and not opciones["reemplazar"]:
            raise CommandError(
                "Ese usuario ya tiene datos. Usa --reemplazar para borrarlos "
                "y cargar la demostración."
            )
        if opciones["reemplazar"]:
            for m in (Deuda, Gasto, Ingreso):
                m.objects.filter(usuario=usuario).delete()

        for desc, monto, tipo in INGRESOS:
            Ingreso.objects.create(usuario=usuario, descripcion=desc, monto=monto, tipo=tipo)
        for desc, monto, cat, tipo in GASTOS:
            Gasto.objects.create(usuario=usuario, descripcion=desc, monto=monto,
                                 categoria=cat, tipo=tipo)
        for nombre, saldo, tasa, minimo, cuota, restantes, fija, dia in DEUDAS:
            Deuda.objects.create(usuario=usuario, nombre=nombre, saldo=saldo,
                                 tasa_mensual_pct=tasa, pago_minimo=minimo,
                                 cuota_pactada=cuota, cuotas_restantes=restantes,
                                 cuota_fija=fija, dia_vencimiento=dia)

        self.stdout.write(self.style.SUCCESS(
            f"Datos de demostración cargados para '{usuario.username}'."))