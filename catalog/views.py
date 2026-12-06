from django.shortcuts import render

from catalog.services.products import get_visible_products


def product_list(request):
    search_query = request.GET.get("q", "").strip()[:200]
    products = get_visible_products(search_query)
    return render(
        request,
        "catalog/product_list.html",
        {"products": products, "search_query": search_query},
    )
