from django.db.models import Q

from catalog.models import Product


def get_visible_products(query=""):
    products = Product.objects.filter(is_active=True).order_by("name")
    for word in query.split():
        products = products.filter(Q(name__icontains=word) | Q(description__icontains=word))
    return products
