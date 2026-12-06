from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import ModelAdmin

from catalog.models import Product


class StockLevelFilter(admin.SimpleListFilter):
    title = "Остаток"
    parameter_name = "stock_status"

    def lookups(self, request, model_admin):
        return (("low", "Заканчивается (1–5 шт.)"), ("out", "Нет в наличии"))

    def queryset(self, request, queryset):
        if self.value() == "low":
            return queryset.filter(stock__range=(1, 5))
        if self.value() == "out":
            return queryset.filter(stock=0)
        return queryset


@admin.register(Product)
class ProductAdmin(ModelAdmin):
    list_display = ("name", "image_preview", "price", "stock", "is_active", "updated_at")
    list_editable = ("price", "stock", "is_active")
    list_filter = ("is_active", StockLevelFilter)
    list_filter_submit = True
    search_fields = ("name", "description")
    readonly_fields = ("image_preview", "created_at", "updated_at")
    list_per_page = 50
    fields = (
        "name",
        "description",
        "image",
        "image_preview",
        "price",
        "stock",
        "is_active",
        "created_at",
        "updated_at",
    )

    @admin.display(description="Фото")
    def image_preview(self, obj):
        if not obj.image:
            return "Нет фотографии"
        return format_html(
            '<img src="{}" alt="" style="width: 64px; height: 64px; object-fit: cover; border-radius: 8px;">',
            obj.image.url,
        )
