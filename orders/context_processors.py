from orders.services.cart import CART_SESSION_KEY


def cart_summary(request):
    cart = request.session.get(CART_SESSION_KEY, {})
    quantity = 0
    if isinstance(cart, dict):
        for value in cart.values():
            try:
                value = int(value)
            except (TypeError, ValueError):
                continue
            if value > 0:
                quantity += value
    return {"cart_quantity": quantity}
