from django.db import transaction

from orders.models import Order


ALLOWED_TRANSITIONS = {
    Order.Status.NEW: {Order.Status.ASSEMBLING, Order.Status.CANCELLED},
    Order.Status.ASSEMBLING: {Order.Status.READY, Order.Status.CANCELLED},
    Order.Status.READY: {Order.Status.ISSUED, Order.Status.CANCELLED},
    Order.Status.ISSUED: set(),
    Order.Status.CANCELLED: set(),
}

NEXT_STATUS = {
    Order.Status.NEW: Order.Status.ASSEMBLING,
    Order.Status.ASSEMBLING: Order.Status.READY,
    Order.Status.READY: Order.Status.ISSUED,
}


class OrderStatusTransitionError(Exception):
    pass


def can_transition(order, new_status):
    return new_status in ALLOWED_TRANSITIONS.get(order.status, set())


def transition_order(order, new_status):
    with transaction.atomic():
        locked_order = Order.objects.select_for_update().get(pk=order.pk)
        if not can_transition(locked_order, new_status):
            raise OrderStatusTransitionError(
                f"Нельзя перевести заказ из статуса «{locked_order.get_status_display()}» "
                f"в «{Order.Status(new_status).label}»."
            )
        locked_order.status = new_status
        locked_order.save(update_fields=["status", "updated_at"])
    return locked_order


def advance_order(order):
    next_status = NEXT_STATUS.get(order.status)
    if next_status is None:
        raise OrderStatusTransitionError("Для этого заказа нет следующего этапа.")
    return transition_order(order, next_status)


def transition_orders(queryset, new_status):
    updated = 0
    skipped = 0
    for order in queryset:
        try:
            transition_order(order, new_status)
        except OrderStatusTransitionError:
            skipped += 1
        else:
            updated += 1
    return updated, skipped
