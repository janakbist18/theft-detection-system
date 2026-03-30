from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout
from store.models import Product, Sale, TheftAlert
from .forms import RegisterForm


@login_required
def dashboard(request):
    total_products = Product.objects.count()
    total_sales = Sale.objects.count()
    total_alerts = TheftAlert.objects.count()
    pending_alerts = TheftAlert.objects.filter(is_resolved=False).count()

    context = {
        'total_products': total_products,
        'total_sales': total_sales,
        'total_alerts': total_alerts,
        'pending_alerts': pending_alerts,
    }
    return render(request, 'accounts/dashboard.html', context)


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    form = RegisterForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')

    return render(request, 'accounts/register.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')