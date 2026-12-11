"""Módulo de registro: ingresos, gastos e inventario de deudas."""
from django.contrib import messages
from django.db.models import Sum
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
import deudas
from graficos import grafico_distribucion, grafico_ingresos_gastos
from .models import Deuda, Gasto, Ingreso, pesos

import base64
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from graficos import grafico_distribucion, grafico_ingresos_gastos


def _suma(qs, campo="monto"):
    return qs.aggregate(t=Sum(campo))["t"] or 0

def _png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


# ---------- Formularios genéricos ----------
class _Formulario(LoginRequiredMixin):
    template_name = "deudas/formulario.html"
    titulo = ""
    mensaje = ""

    def get_queryset(self):
        # Al editar, solo se pueden abrir registros propios (los ajenos dan 404)
        return self.model.objects.filter(usuario=self.request.user)

    def form_valid(self, form):
        form.instance.usuario = self.request.user  # el dueño es quien inició
        respuesta = super().form_valid(form)
        messages.success(self.request, self.mensaje)
        return respuesta

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["titulo"] = self.titulo
        ctx["volver"] = self.success_url
        return ctx


class _Eliminar(LoginRequiredMixin,DeleteView):
    template_name = "deudas/confirmar_eliminar.html"
    mensaje = ""

    def get_queryset(self):
        return self.model.objects.filter(usuario=self.request.user)

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(self.request, self.mensaje)
        return respuesta

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["volver"] = self.success_url
        return ctx


# ---------- Deudas ----------
class DeudaLista(LoginRequiredMixin,ListView):
    model = Deuda
    template_name = "deudas/deuda_lista.html"
    context_object_name = "deudas"

    def get_queryset(self):
        return Deuda.objects.filter(usuario=self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        ctx["saldo_total"] = pesos(_suma(qs, "saldo"))
        ctx["minimo_total"] = pesos(_suma(qs, "pago_minimo"))
        ctx["total_cuotas"] = pesos(sum(d.cuota_efectiva for d in qs))
        return ctx


class DeudaEliminar(_Eliminar):
    model = Deuda
    success_url = reverse_lazy("deuda_lista")
    mensaje = "Deuda eliminada."



class IngresoEliminar(_Eliminar):
    model = Ingreso
    success_url = reverse_lazy("lista")
    mensaje = "Ingreso eliminado."


class GastoEliminar(_Eliminar):
    model = Gasto
    success_url = reverse_lazy("lista")
    mensaje = "Gasto eliminado."


# ---------- Resumen de ingresos y gastos ----------
class Presupuesto(LoginRequiredMixin,TemplateView):
    template_name = "deudas/lista.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        usuario = self.request.user
        mis_deudas = Deuda.objects.filter(usuario=usuario)
        ingresos = Ingreso.objects.filter(usuario=usuario)
        gastos = Gasto.objects.filter(usuario=usuario)


        total_ing = _suma(ingresos)
        total_gas = _suma(gastos)
        minimo = _suma(Deuda.objects.all(), "pago_minimo")
        deudas = list(Deuda.objects.all())
        total_cuotas = sum(d.cuota_efectiva for d in deudas)
        disponible_num = total_ing - total_gas

        # Carga financiera: parte del ingreso que se va en los pagos mínimos de las deudas
        carga = round(total_cuotas / total_ing * 100, 1) if total_ing else None
        if carga is None:
            nivel, color = "Sin ingresos registrados", "secondary"
        elif carga <= 30:
            nivel, color = "Saludable", "success"
        elif carga <= 50:
            nivel, color = "Atención", "warning"
        else:
            nivel, color = "Sobreendeudamiento", "danger"


        if not deudas:
            estado_cuotas = None
        elif disponible_num >= total_cuotas:
            estado_cuotas = {"color": "success", "texto": "Tu dinero disponible cubre las cuotas pactadas."}
        elif disponible_num >= minimo:
            estado_cuotas = {"color": "warning",
                             "texto": "Alcanzas para los pagos mínimos, pero no para las cuotas pactadas. La diferencia queda en el saldo y genera interés el mes siguiente."}
        else:
            estado_cuotas = {"color": "danger",
                             "texto": "El dinero disponible no alcanza ni para los pagos mínimos. Lo que no se paga queda en el saldo y genera interés el mes siguiente."}
        por_categoria = [
            {"nombre": nombre, "monto": pesos(_suma(gastos.filter(categoria=cod)))}
            for cod, nombre in Gasto.CATEGORIAS if gastos.filter(categoria=cod).exists()
        ]
        ctx.update({
            "ingresos": ingresos, "gastos": gastos,
            "ing_fijos": pesos(_suma(ingresos.filter(tipo="FIJO"))),
            "ing_variables": pesos(_suma(ingresos.filter(tipo="VARIABLE"))),
            "gas_fijos": pesos(_suma(gastos.filter(tipo="FIJO"))),
            "gas_variables": pesos(_suma(gastos.filter(tipo="VARIABLE"))),
            "total_ingresos": pesos(total_ing), "total_gastos": pesos(total_gas),
            "disponible": pesos(total_ing - total_gas),
            "disponible_negativo": total_ing - total_gas < 0,
            "minimo_fmt": pesos(total_cuotas),
            "carga": carga, "nivel": nivel, "color": color,
            "por_categoria": por_categoria,
            "g_distribucion": _png(grafico_distribucion(
                total_ing,
                [(n, _suma(gastos.filter(categoria=c))) for c, n in Gasto.CATEGORIAS],
                total_cuotas)),
            "g_barras": _png(grafico_ingresos_gastos(
                _suma(ingresos.filter(tipo="FIJO")), _suma(ingresos.filter(tipo="VARIABLE")),
                _suma(gastos.filter(tipo="FIJO")), _suma(gastos.filter(tipo="VARIABLE")))),
            "extra": pesos(max(total_ing - total_gas - minimo, 0)),
            "no_alcanza": total_ing - total_gas < minimo,
            "cuotas": deudas, "total_cuotas": pesos(total_cuotas), "estado_cuotas": estado_cuotas,
            "libre_cuotas": pesos(max(disponible_num - total_cuotas, 0)),
            "pasa_cuotas": disponible_num < total_cuotas,
            "diferencia_cuotas": pesos(abs(disponible_num - total_cuotas)),
        })
        return ctx

