from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.conf import settings



def pesos(n):
    """Formato chileno: 1250000 -> $1.250.000"""
    return f"${n:,.0f}".replace(",", ".")


class Ingreso(models.Model):
    """Ingreso mensual: sueldo y otras fuentes, fijas o variables."""
    FIJO = "FIJO"
    VARIABLE = "VARIABLE"
    TIPOS = [(FIJO, "Fijo"), (VARIABLE, "Variable")]

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    descripcion = models.CharField("Descripción", max_length=80)
    monto = models.PositiveIntegerField("Monto mensual ($)")
    tipo = models.CharField(
        "Tipo", max_length=8, choices=TIPOS, default=FIJO,
        help_text="Fijo: llega todos los meses por el mismo monto. Variable: cambia de un mes a otro.",
    )

    class Meta:
        ordering = ["tipo", "-monto"]

    @property
    def monto_fmt(self):
        return pesos(self.monto)

    def __str__(self):
        return f"{self.descripcion} ({self.get_tipo_display()}): {self.monto_fmt}"


class Gasto(models.Model):
    """Gasto mensual clasificado por categoría y por tipo (no incluye el pago de deudas)."""
    FIJO = "FIJO"
    VARIABLE = "VARIABLE"
    TIPOS = [(FIJO, "Fijo"), (VARIABLE, "Variable")]

    CATEGORIAS = [
        ("VIVIENDA", "Vivienda (arriendo, dividendo)"),
        ("ALIMENTACION", "Alimentación"),
        ("TRANSPORTE", "Transporte"),
        ("SERVICIOS", "Servicios básicos (luz, agua, gas, internet)"),
        ("EDUCACION", "Educación"),
        ("SALUD", "Salud"),
        ("OTROS", "Otros"),
    ]
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    descripcion = models.CharField("Descripción", max_length=80)
    monto = models.PositiveIntegerField("Monto mensual ($)")
    categoria = models.CharField("Categoría", max_length=14, choices=CATEGORIAS, default="OTROS")
    tipo = models.CharField(
        "Tipo", max_length=8, choices=TIPOS, default=FIJO,
        help_text="Fijo: se repite todos los meses (arriendo, cuentas). Variable: cambia (salidas, compras).",
    )

    class Meta:
        ordering = ["tipo", "categoria", "-monto"]

    @property
    def monto_fmt(self):
        return pesos(self.monto)

    def __str__(self):
        return f"{self.descripcion} ({self.get_tipo_display()}): {self.monto_fmt}"


class Deuda(models.Model):
    """Una obligación: saldo, tasa, cuota y vencimiento.

    Con tasa 0 representa las cuotas sin interés: S(n) = S(0) - P*n.
    """
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    nombre = models.CharField(max_length=60)
    saldo = models.PositiveIntegerField("Monto adeudado ($)")
    tasa_mensual_pct = models.DecimalField(
        "Tasa de interés mensual (%)", max_digits=5, decimal_places=2, default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("20"))],
        help_text="Ejemplo: 3,4. Usa 0 para cuotas sin interés.",
    )
    pago_minimo = models.PositiveIntegerField(
        "Pago mínimo ($)",
        help_text="Lo menos que acepta la tarjeta para no caer en mora.",
    )
    cuota_pactada = models.PositiveIntegerField(
        "Cuota pactada ($)", null=True, blank=True,
        help_text="Lo que se acordó pagar cada mes. Si se deja vacío, se asume igual al pago mínimo.",
    )
    cuotas_restantes = models.PositiveSmallIntegerField("Cuotas restantes", null=True, blank=True)

    cuota_fija = models.BooleanField(
        "Cuota fija", default=False,
        help_text="Marca los créditos de cuota fija (consumo, hipotecario): se pagan siempre igual y no reciben dinero extra.",
    )
    dia_vencimiento = models.PositiveSmallIntegerField(
        "Día de vencimiento", null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(31)],
    )

    class Meta:
        ordering = ["nombre"]

    @property
    def tasa(self):
        """Tasa como fracción (3,4 % -> 0.034), que es lo que recibe modelo.py."""
        return float(self.tasa_mensual_pct) / 100

    @property
    def saldo_fmt(self):
        return pesos(self.saldo)

    @property
    def pago_minimo_fmt(self):
        return pesos(self.pago_minimo)

    @property
    def cuota_efectiva(self):
        """Cuota pactada; si no se indicó, se usa el pago mínimo."""
        return self.cuota_pactada or self.pago_minimo

    @property
    def cuota_pactada_fmt(self):
        return pesos(self.cuota_efectiva)

    @property
    def tasa_fmt(self):
        return f"{self.tasa_mensual_pct:.2f}".replace(".", ",")

    def __str__(self):
        return f"{self.nombre}: {self.saldo_fmt}"

