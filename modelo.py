"""Modelo matemático: evolución de deudas y estrategias de pago."""
import numpy as np
from math import ceil, log

def simular(S0, r, minimo, presupuesto, estrategia, max_meses=360):
    """Simula mes a mes y devuelve meses, interés total, historia de saldos y matriz de pagos."""
    S = np.array(S0, dtype=float)
    r = np.array(r, dtype=float)
    minimo = np.array(minimo, dtype=float)

    historia = [S.copy()]
    pagos = []
    interes_total = 0
    mes = 0

    while S.sum() > 0 and mes < max_meses:
        mes += 1
        interes = np.round(r * S)          # interés de cada deuda: r_i * S_i
        interes_total += interes.sum()
        S = S + interes

        pago = np.zeros(len(S))
        resto = presupuesto
        for i in range(len(S)):            # 1) pagos mínimos
            p = min(S[i], minimo[i], resto)
            pago[i] += p
            S[i] -= p
            resto -= p

        activas = [i for i in range(len(S)) if S[i] > 0]
        if estrategia == "nieve":          # 2) extra: menor saldo primero
            orden = sorted(activas, key=lambda i: (S[i], -r[i]))
        else:                              #    extra: mayor tasa primero
            orden = sorted(activas, key=lambda i: (-r[i], S[i]))
        for i in orden:
            p = min(S[i], resto)
            pago[i] += p
            S[i] -= p
            resto -= p

        pagos.append(pago)
        historia.append(S.copy())

    termino = S.sum() == 0
    return {
        "meses": mes if termino else None,
        "interes_total": int(interes_total),
        "historia": np.array(historia),    # (meses + 1) x deudas
        "pagos": np.array(pagos).T,        # matriz C: deudas x meses
    }


def comparar(S0, r, minimo, presupuesto):
    nieve = simular(S0, r, minimo, presupuesto, "nieve")
    avalancha = simular(S0, r, minimo, presupuesto, "avalancha")
    return nieve, avalancha

def solo_minimo(S0, r, minimo, max_meses=360):
    """Escenario 'pagar solo el mínimo': cada deuda se paga por separado, sin pago extra.

    Cada mes el saldo crece con el interés y baja solo en el pago mínimo:
    S(n+1) = (1 + r)·S(n) − mínimo. Si el mínimo no supera el interés (r·S), la deuda
    nunca termina. A diferencia de las estrategias, el dinero de una deuda ya pagada
    no se reasigna a las demás.
    """
    S = np.array(S0, dtype=float)
    r = np.array(r, dtype=float)
    minimo = np.array(minimo, dtype=float)

    historia = [S.copy()]
    pagos = []
    interes_total = 0
    mes = 0

    while S.sum() > 0 and mes < max_meses:
        mes += 1
        interes = np.round(r * S)
        interes_total += interes.sum()
        S = S + interes
        pago = np.minimum(S, minimo)
        S = S - pago
        pagos.append(pago)
        historia.append(S.copy())

    termino = S.sum() == 0
    return {
        "meses": mes if termino else None,
        "interes_total": int(interes_total),
        "historia": np.array(historia),
        "pagos": np.array(pagos).T,
    }


def meses_para_saldar(S0, r, pago):
    """n = ln(P / (P - r*S0)) / ln(1 + r). Válida si P > r*S0.

    Devuelve None si el pago no alcanza a cubrir el interés (la deuda no baja).
    Con r = 0 (cuotas sin interés) queda n = S0 / P.
    """
    if pago <= 0:
        return None
    if r == 0:
        return S0 / pago
    if pago <= r * S0:
        return None
    return log(pago / (pago - r * S0)) / log(1 + r)