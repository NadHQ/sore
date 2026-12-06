CART_SESSION_KEY = "cart"
MAX_QUANTITY = 999


class CartValidationError(Exception):
    pass


def _get_cart(session):
    cart = session.get(CART_SESSION_KEY, {})
    return cart if isinstance(cart, dict) else {}


def _save_cart(session, cart):
    session[CART_SESSION_KEY] = cart
    session.modified = True


def _get_active_product(product_id):
    from catalog.models import Product

    try:
        return Product.objects.get(pk=product_id, is_active=True)
    except Product.DoesNotExist as exc:
        raise CartValidationError("Этот товар больше недоступен.") from exc


def add_to_cart(session, product_id, quantity):
    product = _get_active_product(product_id)
    cart = _get_cart(session).copy()
    key = str(product.pk)
    new_quantity = int(cart.get(key, 0)) + quantity

    if new_quantity > MAX_QUANTITY:
        raise CartValidationError(f"Можно заказать не больше {MAX_QUANTITY} шт. одного товара.")
    if new_quantity > product.stock:
        if product.stock == 0:
            raise CartValidationError(f"Товар «{product.name}» закончился.")
        raise CartValidationError(f"Товара «{product.name}» осталось только {product.stock} шт.")

    cart[key] = new_quantity
    _save_cart(session, cart)
    return product


def update_cart_item(session, product_id, quantity):
    cart = _get_cart(session).copy()
    key = str(product_id)

    if quantity == 0:
        cart.pop(key, None)
        _save_cart(session, cart)
        return None

    product = _get_active_product(product_id)
    if quantity > product.stock:
        raise CartValidationError(f"Товара «{product.name}» осталось только {product.stock} шт.")

    cart[key] = quantity
    _save_cart(session, cart)
    return product


def remove_from_cart(session, product_id):
    cart = _get_cart(session).copy()
    cart.pop(str(product_id), None)
    _save_cart(session, cart)


def clear_cart(session):
    if CART_SESSION_KEY in session:
        del session[CART_SESSION_KEY]
        session.modified = True


def get_cart_details(session):
    from decimal import Decimal

    from catalog.models import Product

    cart = _get_cart(session)
    product_ids = []
    for key in cart:
        try:
            product_ids.append(int(key))
        except (TypeError, ValueError):
            continue

    products = Product.objects.filter(pk__in=product_ids, is_active=True).in_bulk()
    items = []
    total = Decimal("0.00")
    cleaned_cart = {}

    for key, raw_quantity in cart.items():
        try:
            product_id = int(key)
            quantity = int(raw_quantity)
        except (TypeError, ValueError):
            continue
        product = products.get(product_id)
        if product is None or quantity < 1 or quantity > MAX_QUANTITY:
            continue
        line_total = product.price * quantity
        items.append({"product": product, "quantity": quantity, "line_total": line_total})
        total += line_total
        cleaned_cart[key] = quantity

    items.sort(key=lambda item: item["product"].name)
    if cleaned_cart != cart:
        _save_cart(session, cleaned_cart)

    return {"items": items, "total": total, "quantity": sum(item["quantity"] for item in items)}
