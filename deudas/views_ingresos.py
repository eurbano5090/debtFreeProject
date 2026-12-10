"""Vistas para agregar y editar ingresos."""
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView

from .forms_ingresos import IngresoForm
from .models import Ingreso
from .registro import _Formulario


class IngresoCrear(_Formulario, CreateView):
    model = Ingreso
    form_class = IngresoForm
    success_url = reverse_lazy("lista")
    titulo = "Agregar ingreso"
    mensaje = "Ingreso agregado."


class IngresoEditar(_Formulario, UpdateView):
    model = Ingreso
    form_class = IngresoForm
    success_url = reverse_lazy("lista")
    titulo = "Editar ingreso"
    mensaje = "Ingreso actualizado."
