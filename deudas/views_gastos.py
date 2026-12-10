"""Vistas para agregar y editar gastos."""
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView

from .forms_gastos import GastoForm
from .models import Gasto
from .registro import _Formulario


class GastoCrear(_Formulario, CreateView):
    model = Gasto
    form_class = GastoForm
    success_url = reverse_lazy("lista")
    titulo = "Agregar gasto"
    mensaje = "Gasto agregado."


class GastoEditar(_Formulario, UpdateView):
    model = Gasto
    form_class = GastoForm
    success_url = reverse_lazy("lista")
    titulo = "Editar gasto"
    mensaje = "Gasto actualizado."