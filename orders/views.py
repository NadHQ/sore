from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from orders.forms import AddToCartForm, UpdateCartItemForm
from orders.models import Order
from orders.services.cart import (
    CartValidationError,
    add_to_cart,
    clear_cart,
    get_cart_details,
    remove_from_cart,
    update_cart_item,
)
from orders.services.orders import OrderValidationError, create_order


def cart_detail(request):
    cart = get_cart_details(request.session)
    return render(request, "orders/cart_detail.html", {"cart": cart})


@require_POST
def cart_add(request, product_id):
    form = AddToCartForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Введите количество от 1 до 999.")
        return redirect("catalog:product_list")

    try:
        product = add_to_cart(request.session, product_id, form.cleaned_data["quantity"])
    except CartValidationError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"«{product.name}» добавлен в корзину.")
    return redirect("catalog:product_list")


@require_POST
def cart_update(request, product_id):
    form = UpdateCartItemForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Введите количество от 0 до 999.")
        return redirect("orders:cart_detail")

    try:
        update_cart_item(request.session, product_id, form.cleaned_data["quantity"])
    except CartValidationError as exc:
        messages.error(request, str(exc))
    return redirect("orders:cart_detail")


@require_POST
def cart_remove(request, product_id):
    remove_from_cart(request.session, product_id)
    return redirect("orders:cart_detail")


def checkout(request):
    cart = get_cart_details(request.session)
    if not cart["items"]:
        messages.info(request, "Сначала добавьте товары в корзину.")
        return redirect("orders:cart_detail")

    if request.method == "POST":
        try:
            order = create_order(cart)
        except OrderValidationError as exc:
            messages.error(request, str(exc))
            return redirect("orders:cart_detail")

        clear_cart(request.session)
        request.session["last_order_id"] = order.pk
        return redirect("orders:order_success")

    return render(request, "orders/checkout.html", {"cart": cart})


def order_success(request):
    order_id = request.session.get("last_order_id")
    if order_id is None:
        return redirect("catalog:product_list")
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=order_id)
    return render(request, "orders/order_success.html", {"order": order})
