import base64
import io

import matplotlib
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required

matplotlib.use("Agg")  # sin ventana: el gráfico se entrega como imagen
import matplotlib.pyplot as plt


from django.db.models import Sum
from django.shortcuts import render
from math import ceil, log

import datos
from graficos import grafico_comparacion, grafico_por_deuda
from modelo import comparar, solo_minimo, meses_para_saldar

from .models import Deuda, Gasto, Ingreso



def _a_base64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def _pesos(n):
    return f"${n:,.0f}".replace(",", ".")


def _cargar_datos(usuario):
    """Lee deudas, ingresos y gastos. Usa las mismas cifras que la página de ingresos y gastos."""
    deudas = list(Deuda.objects.filter(usuario=usuario).order_by("id"))
    if not deudas:
        return {
            "origen": "ejemplo",
            "nombres": datos.NOMBRES, "saldos": datos.SALDOS,
            "tasas": datos.TASAS, "minimos": datos.MINIMOS, "cuotas": datos.MINIMOS,
            "es_fija": [False] * len(datos.SALDOS),
            "sim_nombres": datos.NOMBRES, "sim_saldos": datos.SALDOS,
            "sim_tasas": datos.TASAS, "sim_minimos": datos.MINIMOS, "sim_cuotas": datos.MINIMOS,
            "cuota_fijas": 0,
            "ingresos": None, "gastos": None, "disponible": datos.PRESUPUESTO,
        }
    ingresos = Ingreso.objects.filter(usuario=usuario).aggregate(t=Sum("monto"))["t"] or 0
    gastos = Gasto.objects.filter(usuario=usuario).aggregate(t=Sum("monto"))["t"] or 0
    rotativas = [x for x in deudas if not x.cuota_fija]   # reciben dinero extra
    return {
        "origen": "base",
        # Las cuatro deudas, para la tabla y los totales
        "nombres": [x.nombre for x in deudas],
        "saldos": [x.saldo for x in deudas],
        "tasas": [x.tasa for x in deudas],               # fracción: 3,4 % -> 0.034
        "minimos": [x.pago_minimo for x in deudas],
        "cuotas": [x.cuota_efectiva for x in deudas],
        "es_fija": [x.cuota_fija for x in deudas],
        # Solo las rotativas, para la simulación
        "sim_nombres": [x.nombre for x in rotativas],
        "sim_saldos": [x.saldo for x in rotativas],
        "sim_tasas": [x.tasa for x in rotativas],
        "sim_minimos": [x.pago_minimo for x in rotativas],
        "sim_cuotas": [max(x.cuota_efectiva, x.pago_minimo) for x in rotativas],  # pago base: la cuota (nunca menos que el mínimo)
        "cuota_fijas": sum(x.cuota_efectiva for x in deudas if x.cuota_fija),
        "ingresos": ingresos, "gastos": gastos,
        "disponible": ingresos - gastos,                 # igual que la lista
    }

def _texto_meses(n):
    """Formato para la tabla: 2,5 (3 pagos)."""
    if n is None:
        return "No termina"
    return f"{n:.1f}".replace(".", ",") + f" ({ceil(n)} pagos)"

@login_required
def inicio(request):
    if not Deuda.objects.filter(usuario=request.user).exists():
        return render(request, "deudas/sin_deudas.html")

    d = _cargar_datos(request.user)
    cuotas_total = sum(d["cuotas"])  # igual que "total_cuotas" de la lista
    libres = max(d["disponible"] - cuotas_total, 0)  # igual que "libre_cuotas" de la lista

    try:
        presupuesto = int(request.GET.get("presupuesto", d["disponible"]))
    except ValueError:
        presupuesto = d["disponible"]

    # El dinero debe cubrir al menos las cuotas pactadas
    no_alcanza = presupuesto < cuotas_total

    # Las deudas de cuota fija se pagan aparte; el resto del dinero va a las rotativas
    presupuesto_sim = max(presupuesto - d["cuota_fijas"], 0)

    nieve, avalancha = comparar(d["sim_saldos"], d["sim_tasas"], d["sim_minimos"], presupuesto_sim)
    solo = solo_minimo(d["sim_saldos"], d["sim_tasas"], d["sim_minimos"])
    filas = [
        {"nombre": n, "saldo": _pesos(s), "tasa": f"{t * 100:.2f}".replace(".", ","),
         "minimo": _pesos(m), "cuota": _pesos(c), "meses": _texto_meses(meses_para_saldar(s, t, c))}
        for n, s, t, m, c in zip(d["nombres"], d["saldos"], d["tasas"], d["minimos"], d["cuotas"])
    ]
    interes_n, interes_a = nieve["interes_total"], avalancha["interes_total"]
    if interes_a < interes_n:
        gana = "avalancha"
    elif interes_n < interes_a:
        gana = "nieve"
    else:
        gana = "empate"

    # Comparación del pago mínimo contra la mejor estrategia
    mejor = nieve if nieve["interes_total"] <= avalancha["interes_total"] else avalancha
    if solo["meses"] is None:
        minimo_info = {"termina": False}
    else:
        minimo_info = {
            "termina": True,
            "meses": solo["meses"],
            "interes": _pesos(solo["interes_total"]),
            "meses_extra": solo["meses"] - (mejor["meses"] or 0),
            "interes_extra": _pesos(solo["interes_total"] - mejor["interes_total"]),
        }

    contexto = {
        "origen": d["origen"],
        "gana": gana,
        "deuda_total": _pesos(sum(d["saldos"])),
        "disponible_fmt": _pesos(d["disponible"]),
        "presupuesto_fmt": _pesos(presupuesto),
        "cantidad_deudas": len(d["saldos"]),
        "ingresos": _pesos(d["ingresos"]) if d["ingresos"] is not None else None,
        "gastos": _pesos(d["gastos"]) if d["gastos"] is not None else None,
        "presupuesto": presupuesto,
        "no_alcanza": no_alcanza,
        "deudas": filas,
        "nieve": {"meses": nieve["meses"], "interes": _pesos(nieve["interes_total"])},
        "avalancha": {"meses": avalancha["meses"], "interes": _pesos(avalancha["interes_total"])},
        "ahorro": _pesos(nieve["interes_total"] - avalancha["interes_total"]),
        "solo_minimo": minimo_info,
        "cuotas_fmt": _pesos(cuotas_total),
        "minimos_fmt": _pesos(sum(d["minimos"])),
        "libres_fmt": _pesos(libres),
        "cuota_fijas": d["cuota_fijas"],
        "cuota_fijas_fmt": _pesos(d["cuota_fijas"]),
        "g_comparacion": _a_base64(grafico_comparacion(nieve, avalancha, solo)),
        "g_nieve": _a_base64(grafico_por_deuda(nieve, d["sim_nombres"], "Bola de nieve: saldo de cada deuda")),
        "g_avalancha": _a_base64(grafico_por_deuda(avalancha, d["sim_nombres"], "Avalancha: saldo de cada deuda")),
    }
    return render(request, "deudas/inicio.html", contexto)


def pendiente(request, pk=None):
    return HttpResponse("Esta pantalla está en construcción.")