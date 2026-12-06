from django.db.models import Count, Q

from catalog.models import Product
from orders.models import Order


def new_orders_badge(request):
    return Order.objects.filter(status=Order.Status.NEW).count() or None


def dashboard_callback(request, context):
    order_counts = Order.objects.aggregate(
        new=Count("id", filter=Q(status=Order.Status.NEW)),
        assembling=Count("id", filter=Q(status=Order.Status.ASSEMBLING)),
        ready=Count("id", filter=Q(status=Order.Status.READY)),
    )
    product_counts = Product.objects.filter(is_active=True).aggregate(
        low_stock=Count("id", filter=Q(stock__range=(1, 5))),
        out_of_stock=Count("id", filter=Q(stock=0)),
    )
    context.update(
        {
            "order_counts": order_counts,
            "product_counts": product_counts,
            "recent_orders": Order.objects.all()[:6],
        }
    )
    return context
