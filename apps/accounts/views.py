from django.shortcuts import render
from .forms import RegistrationForm
from django.shortcuts import redirect
def register(request):
    if request.method =="POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("login")
    else:
        form = RegistrationForm()
    return render(request ,"accounts/register.html", {"form":form})
