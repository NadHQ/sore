from django.contrib import admin, messages
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group, User
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import action, display

from orders.models import Order, OrderItem
from orders.services.status import (
    OrderStatusTransitionError,
    advance_order as advance_order_status,
    can_transition,
    transition_order,
    transition_orders,
)


class OrderItemInline(TabularInline):
    model = OrderItem
    extra = 0
    max_num = 0
    can_delete = False
    readonly_fields = ("product", "product_name", "unit_price", "quantity", "line_total")

    def has_add_permission(self, request, obj):
        return False


@admin.register(Order)
class OrderAdmin(ModelAdmin):
    list_display = ("number", "created_at", "show_status", "display_total", "items_count")
    list_filter = ("status", "created_at")
    list_filter_submit = True
    search_fields = ("number", "items__product_name")
    readonly_fields = ("number", "status", "total", "created_at", "updated_at")
    fields = ("number", "status", "total", "created_at", "updated_at")
    inlines = (OrderItemInline,)
    date_hierarchy = "created_at"
    list_per_page = 50
    actions = ("mark_assembling", "mark_ready", "mark_issued", "mark_cancelled")
    actions_row = ("advance_order", "cancel_order_row")
    actions_detail = ("start_assembling", "mark_ready_detail", "mark_issued_detail", "cancel_order_detail")

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("items")

    def has_add_permission(self, request):
        return False

    @admin.display(description="Позиций")
    def items_count(self, obj):
        return len(obj.items.all())

    @display(
        description="Статус",
        ordering="status",
        label={
            Order.Status.NEW: "info",
            Order.Status.ASSEMBLING: "warning",
            Order.Status.READY: "success",
            Order.Status.ISSUED: "primary",
            Order.Status.CANCELLED: "danger",
        },
    )
    def show_status(self, obj):
        return obj.status, obj.get_status_display()

    @display(description="Сумма, BYN", ordering="total", formatting="price")
    def display_total(self, obj):
        return obj.total

    def _change_one(self, request, object_id, status, back_to_list=False):
        order = get_object_or_404(Order, pk=object_id)
        try:
            order = transition_order(order, status)
        except OrderStatusTransitionError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, f"Заказ № {order.number}: {order.get_status_display()}.")
        if back_to_list:
            return redirect(reverse("admin:orders_order_changelist"))
        return redirect(reverse("admin:orders_order_change", args=(object_id,)))

    def _change_many(self, request, queryset, status):
        updated, skipped = transition_orders(queryset, status)
        if updated:
            messages.success(request, f"Обновлено заказов: {updated}.")
        if skipped:
            messages.warning(request, f"Пропущено из-за недопустимого перехода: {skipped}.")

    @action(description="Следующий этап", permissions=["advance_order"], url_path="advance")
    def advance_order(self, request, object_id):
        order = get_object_or_404(Order, pk=object_id)
        try:
            order = advance_order_status(order)
        except OrderStatusTransitionError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, f"Заказ № {order.number}: {order.get_status_display()}.")
        return redirect(reverse("admin:orders_order_changelist"))

    def has_advance_order_permission(self, request):
        return request.user.has_perm("orders.change_order")

    @action(description="Отменить заказ", permissions=["cancel_order_row"], url_path="cancel")
    def cancel_order_row(self, request, object_id):
        return self._change_one(request, object_id, Order.Status.CANCELLED, back_to_list=True)

    def has_cancel_order_row_permission(self, request):
        return request.user.has_perm("orders.change_order")

    @action(description="Начать сборку", permissions=["start_assembling"], url_path="start-assembling")
    def start_assembling(self, request, object_id):
        return self._change_one(request, object_id, Order.Status.ASSEMBLING)

    def has_start_assembling_permission(self, request, object_id):
        return self._detail_permission(request, object_id, Order.Status.ASSEMBLING)

    @action(description="Готов к выдаче", permissions=["mark_ready_detail"], url_path="ready")
    def mark_ready_detail(self, request, object_id):
        return self._change_one(request, object_id, Order.Status.READY)

    def has_mark_ready_detail_permission(self, request, object_id):
        return self._detail_permission(request, object_id, Order.Status.READY)

    @action(description="Отметить выданным", permissions=["mark_issued_detail"], url_path="issued")
    def mark_issued_detail(self, request, object_id):
        return self._change_one(request, object_id, Order.Status.ISSUED)

    def has_mark_issued_detail_permission(self, request, object_id):
        return self._detail_permission(request, object_id, Order.Status.ISSUED)

    @action(description="Отменить заказ", permissions=["cancel_order_detail"], url_path="cancel")
    def cancel_order_detail(self, request, object_id):
        return self._change_one(request, object_id, Order.Status.CANCELLED)

    def has_cancel_order_detail_permission(self, request, object_id):
        return self._detail_permission(request, object_id, Order.Status.CANCELLED)

    def _detail_permission(self, request, object_id, status):
        if not request.user.has_perm("orders.change_order"):
            return False
        try:
            order = Order.objects.get(pk=object_id)
        except Order.DoesNotExist:
            return False
        return can_transition(order, status)

    @admin.action(description="Начать сборку")
    def mark_assembling(self, request, queryset):
        self._change_many(request, queryset, Order.Status.ASSEMBLING)

    @admin.action(description="Отметить готовыми к выдаче")
    def mark_ready(self, request, queryset):
        self._change_many(request, queryset, Order.Status.READY)

    @admin.action(description="Отметить выданными")
    def mark_issued(self, request, queryset):
        self._change_many(request, queryset, Order.Status.ISSUED)

    @admin.action(description="Отменить заказы")
    def mark_cancelled(self, request, queryset):
        self._change_many(request, queryset, Order.Status.CANCELLED)


admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    pass


@admin.register(Group)
class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    pass
