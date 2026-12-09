# DebtFree: Ruta libre de deudas

Aplicación web (Django) que modela el pago de deudas en situaciones de sobreendeudamiento.
Compara las estrategias **bola de nieve** y **avalancha** usando sucesiones, sumatorias, vectores y matrices (numpy + matplotlib).

## Modelo matemático

- Recurrencia del saldo: `S(n+1) = (1 + r) · S(n) − P`
- Forma cerrada: `S(n) = (S0 − P/r)(1 + r)^n + P/r`
- Número de pagos (si `P > r·S0`): `n = ln(P / (P − r·S0)) / ln(1 + r)`
- Con `r = 0`: `S(n) = S0 − P·n`
- Interés acumulado: `I = Σ r · S(k)`
- Vector de saldos `S` y vector de tasas `r`: interés del mes = producto punto `r · S`
- Matriz de pagos `C`: total del mes `T(m) = Σ C(i, m)`; dinero disponible `E(m) = ingresos − gastos − T(m)`

## Funcionalidades (según el informe)

| # | Funcionalidad | Dónde |
|---|---|---|
| 1 | Registro de ingresos (fijos y variables) | `/presupuesto/` |
| 2 | Registro de gastos (fijos/variables y por categoría) | `/presupuesto/` |
| 3 | Registro de deudas (saldo, cuotas, tasa r, vencimiento) | `/deudas/` |
| 4 | Proyección de pagos | `/` |
| 5 | Comparación de estrategias (nieve vs avalancha) | `/` |
| 6 | Visualización (evolución de deudas, distribución del ingreso, ingresos vs gastos) | `/` y `/presupuesto/` |

La **carga financiera** (pagos mínimos ÷ ingresos) se clasifica así: hasta 30 % Saludable, hasta 50 % Atención, sobre 50 % Sobreendeudamiento.

## Estructura del proyecto

```
DebtsFree/
├── manage.py
├── modelo.py            # simulación: comparar(saldos, tasas, minimos, presupuesto)
├── datos.py             # caso de ejemplo
├── graficos.py          # gráficos matplotlib (comparación, por deuda, dona, barras)
├── main.py              # ejecución por consola
├── requirements.txt
├── config/              # settings.py, urls.py
└── deudas/
    ├── models.py        # Ingreso, Gasto, Deuda
    ├── forms.py         # formularios con estilo Bootstrap
    ├── registro.py      # vistas del módulo de registro (CRUD + Presupuesto)
    ├── views.py         # vista de proyección (inicio)
    ├── urls.py
    ├── admin.py
    ├── static/deudas/css/style.css
    └── templates/deudas/
        ├── base.html  navbar.html  inicio.html
        ├── deuda_lista.html  presupuesto.html
        └── formulario.html  confirmar_eliminar.html
```

## Cómo ejecutarlo

```
pip install django django-bootstrap5 numpy matplotlib
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser   # opcional, para /admin/
python manage.py runserver
```

Abrir http://127.0.0.1:8000/

Mientras no haya deudas registradas, la proyección usa el caso de ejemplo
(saldos 60.000 / 100.000 / 140.000 / 100.000, tasas 2,0 / 3,4 / 3,0 / 2,5 %, presupuesto 50.000):
bola de nieve 10 meses y $63.354 de interés; avalancha 10 meses y $58.160, con un ahorro de $5.194.

## Cómo entrar a la administración

El panel de administración de Django sirve para cargar y revisar datos mientras se terminan los formularios de la app.

1. Activar el entorno e instalar lo necesario (solo la primera vez):
   ```
   pip install django django-bootstrap5 numpy matplotlib
   ```
2. Crear las tablas en **tu** base de datos local (cada integrante tiene la suya):
   ```
   python manage.py makemigrations
   python manage.py migrate
   ```
3. Crear **tu** usuario administrador (solo la primera vez):
   ```
   python manage.py createsuperuser
   ```
   Pide un nombre de usuario (sin espacios), un correo (puede quedar vacío) y una contraseña. Mientras la escribes no se muestra nada en pantalla, es normal.
4. Iniciar el servidor:
   ```
   python manage.py runserver
   ```
5. Abrir http://127.0.0.1:8000/admin/ e iniciar sesión con el usuario del paso 3. También se llega desde el enlace **Administración** del menú.

Dentro del panel, en la sección **DEUDAS**, están las tres tablas del proyecto:

| Tabla | Qué se carga |
|---|---|
| **Ingresos** | Descripción, monto y tipo (Fijo o Variable) |
| **Gastos** | Descripción, monto, categoría y tipo (Fijo o Variable) |
| **Deudas** | Nombre, saldo, tasa mensual (%), pago mínimo, cuota pactada, cuotas restantes y día de vencimiento |

Notas importantes:
- La **tasa mensual** va en porcentaje: un 3 % mensual se escribe `3`, no `0,03`.
- Si la **cuota pactada** se deja vacía, el sistema usa el pago mínimo.
- El pago mínimo no puede ser mayor que el saldo, y la cuota pactada no puede ser menor que el pago mínimo.


## Datos de prueba sugeridos

**Caso "sobreendeudamiento"** (carga financiera 57,1 %, "Te pasas por $100.000" y pagar solo el mínimo tarda 39 meses):

- Ingresos: Sueldo 600000 (Fijo) · Boletas y horas extra 100000 (Variable)
- Gastos: Arriendo 220000 (Vivienda, Fijo) · Luz, agua e internet 45000 (Servicios, Fijo) · Locomoción 35000 (Transporte, Fijo) · Supermercado 80000 (Alimentación, Variable) · Salud y otros 20000 (Salud, Variable)
- Deudas (nombre · saldo · tasa % · mínimo · cuota pactada · vence el día):
  Tarjeta Banco · 1800000 · 3.2 · 90000 · 160000 · 5 /
  Tarjeta casa comercial · 900000 · 3.8 · 45000 · 95000 · 10 /
  Crédito de consumo · 2400000 · 1.9 · 120000 · 120000 · 15 (36 cuotas restantes) /
  Línea de crédito · 400000 · 2.8 · 20000 · 25000 · 25

Con ese caso, la proyección debería mostrar avalancha 26 meses ($2.185.189 de interés), bola de nieve 26 meses ($2.254.651) y solo el mínimo 39 meses ($2.784.223).

## URLs

`/` proyección · `/deudas/` inventario de deudas · `/lista/` ingresos y gastos · `/admin/` administración

## A futuro


- Proyección mes a mes del dinero disponible (opcional).
- Mostrar la carga financiera también en la página de proyección.
