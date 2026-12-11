from django.urls import path

from . import registro, views, views_deudas, views_gastos, views_ingresos,views_cuentas

urlpatterns = [
    # --- Proyección  ---

    path("", views_cuentas.portada, name="portada"),
    path("proyeccion/", views.inicio, name="inicio"),

    # --- Lista de ingresos y gastos ---
    path("lista/", registro.Presupuesto.as_view(), name="lista"),

    path("login/", views_cuentas.iniciar_sesion, name="login"),
    path("registro/", views_cuentas.registrarse, name="registrarse"),
    path("salir/", views_cuentas.cerrar_sesion, name="logout"),

    # --- Deudas ---
    path("deudas/", registro.DeudaLista.as_view(), name="deuda_lista"),
    path("deudas/nueva/", views_deudas.DeudaCrear.as_view(), name="deuda_nueva"),
    path("deudas/<int:pk>/editar/", views_deudas.DeudaEditar.as_view(), name="deuda_editar"),
    path("deudas/<int:pk>/eliminar/", registro.DeudaEliminar.as_view(), name="deuda_eliminar"),

    # --- Ingresos (Millaray) ---
    path("ingresos/nuevo/", views_ingresos.IngresoCrear.as_view(), name="ingreso_nuevo"),
    path("ingresos/<int:pk>/editar/", views_ingresos.IngresoEditar.as_view(), name="ingreso_editar"),
    path("ingresos/<int:pk>/eliminar/", registro.IngresoEliminar.as_view(), name="ingreso_eliminar"),

    # --- Gastos (Vicente) ---
    path("gastos/nuevo/", views_gastos.GastoCrear.as_view(), name="gasto_nuevo"),
    path("gastos/<int:pk>/editar/", views_gastos.GastoEditar.as_view(), name="gasto_editar"),
    path("gastos/<int:pk>/eliminar/", registro.GastoEliminar.as_view(), name="gasto_eliminar"),
]