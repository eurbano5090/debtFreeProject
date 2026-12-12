"""Formulario de deudas: los mismos campos del administrador, con validaciones propias."""
from django import forms

from .models import Deuda


class DeudaForm(forms.ModelForm):
    class Meta:
        model = Deuda
        fields = [
            "nombre", "saldo", "tasa_mensual_pct",
            "pago_minimo", "cuota_pactada",
            "cuotas_restantes", "dia_vencimiento","cuota_fija",
        ]
        widgets = {
            "tasa_mensual_pct": forms.NumberInput(attrs={"step": "0.01", "min": "0", "max": "20"}),
            "dia_vencimiento": forms.NumberInput(attrs={"min": "1", "max": "31"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Estilo Bootstrap: las casillas usan otra clase que los campos de texto
        for campo in self.fields.values():
            if isinstance(campo.widget, forms.CheckboxInput):
                campo.widget.attrs["class"] = "form-check-input"
            else:
                campo.widget.attrs["class"] = "form-control"
        self.fields["cuota_fija"].label = "Cuota fija (crédito de consumo, hipotecario, automotriz)"
        self.fields["cuota_fija"].help_text = (
            "Márcalo si pagas la misma cuota todos los meses hasta terminar. "
            "Estas deudas no reciben dinero extra en la estrategia."
        )

    def clean(self):
        datos = super().clean()
        saldo = datos.get("saldo")
        minimo = datos.get("pago_minimo")
        cuota = datos.get("cuota_pactada")

        if saldo is not None and saldo <= 0:
            self.add_error("saldo", "El monto adeudado debe ser mayor que 0.")
        if saldo is not None and minimo is not None and minimo > saldo:
            self.add_error("pago_minimo", "El pago mínimo no puede ser mayor que el monto adeudado.")
        if cuota is not None and minimo is not None and cuota < minimo:
            self.add_error("cuota_pactada", "La cuota pactada no puede ser menor que el pago mínimo.")
        if cuota is not None and saldo is not None and cuota > saldo:
            self.add_error("cuota_pactada", "La cuota pactada no puede ser mayor que el monto adeudado.")
        return datos