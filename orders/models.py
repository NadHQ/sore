from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

from catalog.models import Product


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новый"
        ASSEMBLING = "assembling", "Собирается"
        READY = "ready", "Готов к выдаче"
        ISSUED = "issued", "Выдан"
        CANCELLED = "cancelled", "Отменён"

    number = models.CharField(
        "Номер заказа",
        max_length=6,
        unique=True,
        validators=[RegexValidator(r"^\d{6}$", "Номер должен состоять из шести цифр.")],
    )
    total = models.DecimalField(
        "Сумма",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"

    def __str__(self):
        return f"Заказ № {self.number}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Заказ",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        related_name="order_items",
        null=True,
        blank=True,
        verbose_name="Товар",
    )
    product_name = models.CharField("Название на момент заказа", max_length=200)
    unit_price = models.DecimalField(
        "Цена на момент заказа",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    quantity = models.PositiveSmallIntegerField(
        "Количество",
        validators=[MinValueValidator(1), MaxValueValidator(999)],
    )
    line_total = models.DecimalField("Сумма позиции", max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = "Позиция заказа"
        verbose_name_plural = "Позиции заказа"

    def __str__(self):
        return f"{self.product_name} × {self.quantity}"
