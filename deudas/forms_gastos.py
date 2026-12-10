"""Formulario de gastos: los mismos campos del administrador, con validaciones propias."""
from django import forms

from .models import Gasto


class GastoForm(forms.ModelForm):
    class Meta:
        model = Gasto
        fields = ["descripcion", "monto", "categoria", "tipo"]
        widgets = {
            "monto": forms.NumberInput(attrs={"min": "1", "step": "1"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Estilo Bootstrap para todos los campos
        for campo in self.fields.values():
            es_select = isinstance(campo.widget, forms.Select)
            campo.widget.attrs["class"] = "form-select" if es_select else "form-control"

    def clean_descripcion(self):
        descripcion = self.cleaned_data["descripcion"].strip()
        if not descripcion:
            self.add_error("descripcion", "La descripción no puede estar vacía.")
        return descripcion

    def clean(self):
        datos = super().clean()
        monto = datos.get("monto")

        if monto is not None and monto <= 0:
            self.add_error("monto", "El monto debe ser mayor que 0.")
        return datos