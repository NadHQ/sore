import secrets
from decimal import Decimal

from django.db import IntegrityError, transaction

from catalog.models import Product
from orders.models import Order, OrderItem
from orders.services.cart import MAX_QUANTITY


class OrderValidationError(Exception):
    pass


def _generate_number():
    return str(secrets.randbelow(900000) + 100000)


def _create_with_unique_number(total):
    for _ in range(20):
        try:
            with transaction.atomic():
                return Order.objects.create(number=_generate_number(), total=total)
        except IntegrityError:
            continue
    raise RuntimeError("Не удалось сгенерировать уникальный номер заказа.")


def create_order(cart_data):
    items = cart_data["items"]
    if not items:
        raise OrderValidationError("Корзина пуста.")

    requested = {item["product"].pk: item["quantity"] for item in items}
    with transaction.atomic():
        products = Product.objects.select_for_update().filter(pk__in=requested).in_bulk()

        order_items = []
        total = Decimal("0.00")
        for product_id, quantity in requested.items():
            product = products.get(product_id)
            if product is None or not product.is_active:
                raise OrderValidationError("Один из товаров больше недоступен. Обновите корзину.")
            if quantity < 1 or quantity > MAX_QUANTITY:
                raise OrderValidationError("Указано недопустимое количество товара.")
            if quantity > product.stock:
                raise OrderValidationError(
                    f"Товара «{product.name}» осталось только {product.stock} шт. Измените корзину."
                )

            line_total = product.price * quantity
            total += line_total
            order_items.append(
                OrderItem(
                    product=product,
                    product_name=product.name,
                    unit_price=product.price,
                    quantity=quantity,
                    line_total=line_total,
                )
            )
            product.stock -= quantity
            product.save(update_fields=["stock", "updated_at"])

        order = _create_with_unique_number(total)
        for item in order_items:
            item.order = order
        OrderItem.objects.bulk_create(order_items)

    return order
