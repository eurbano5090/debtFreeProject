from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render


def registrarse(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Registro realizado exitosamente")
            return redirect("login")
    else:
        form = UserCreationForm()
    return render(request, "deudas/registro.html", {"form": form})


def iniciar_sesion(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("inicio")
        messages.error(request, "Usuario o clave incorrectos")
    return render(request, "deudas/login.html")


def cerrar_sesion(request):
    logout(request)
    return redirect("login")

def portada(request):
    if request.user.is_authenticated:
        return redirect("inicio")
    return render(request, "deudas/portada.html")


def cerrar_sesion(request):
    logout(request)
    return redirect("portada")