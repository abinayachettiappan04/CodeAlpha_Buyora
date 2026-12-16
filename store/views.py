
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login, logout
from django.db.models import Q
from .models import Product


def home(request):
    query = request.GET.get('q')

    products = Product.objects.all()

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(category__icontains=query) |
            Q(description__icontains=query)
        )

    return render(request, 'store/home.html', {
        'products': products,
        'query': query
    })


def product_detail(request, id):
    product = Product.objects.get(id=id)

    return render(request, 'store/product_detail.html', {
        'product': product
    })
def add_to_cart(request, id):
    product = get_object_or_404(Product, id=id)

    cart = request.session.get('cart', {})

    product_id = str(product.id)
    cart[product_id] = cart.get(product_id, 0) + 1

    request.session['cart'] = cart

    return redirect('cart')


def cart(request):
    cart_items = request.session.get('cart', {})
    products = []

    for product_id, quantity in cart_items.items():
        product = get_object_or_404(Product, id=product_id)
        products.append({
            'product': product,
            'quantity': quantity,
            'total': product.price * quantity
        })

    return render(request, 'store/cart.html', {
        'products': products
    })

def remove_from_cart(request, id):
    cart = request.session.get('cart', {})
    product_id = str(id)

    if product_id in cart:
        del cart[product_id]

    request.session['cart'] = cart
    return redirect('cart')


def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()

    return render(request, 'store/register.html', {
        'form': form
    })
def user_login(request):
    from django.contrib.auth.forms import AuthenticationForm

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
    else:
        form = AuthenticationForm()

    return render(request, 'store/login.html', {
        'form': form
    })

def user_logout(request):
    logout(request)
    return redirect('home')

from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.db import transaction
from .models import Order, OrderItem


@login_required
def checkout(request):
    cart_items = request.session.get('cart', {})

    if not cart_items:
        return redirect('cart')

    if request.method == 'POST':
        address = request.POST.get('address')
        phone = request.POST.get('phone')

        if not address or not phone:
            return render(request, 'store/checkout.html', {
                'error': 'Please enter your address and phone number.'
            })

        try:
            with transaction.atomic():
                order_total = Decimal('0.00')
                order = Order.objects.create(
                    user=request.user,
                    address=address,
                    phone=phone,
                    total_amount=Decimal('0.00')
                )

                for product_id, quantity in cart_items.items():
                    product = Product.objects.get(id=product_id)

                    if quantity <= 0 or product.stock < quantity:
                        raise ValueError('Insufficient stock.')

                    price = product.price
                    order_total += price * quantity

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        quantity=quantity,
                        price=price
                    )

                    product.stock -= quantity
                    product.save()

                order.total_amount = order_total
                order.save()

            request.session['cart'] = {}
            return redirect('order_success', id=order.id)

        except (Product.DoesNotExist, ValueError):
            return render(request, 'store/checkout.html', {
                'error': 'A product is unavailable or stock is insufficient.'
            })

    return render(request, 'store/checkout.html')
def order_success(request, id):
    order = get_object_or_404(Order, id=id)
    return render(request, 'store/order_success.html', {
        'order': order
    })