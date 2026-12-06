from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from catalog.validators import validate_image_size


class Product(models.Model):
    name = models.CharField("Название", max_length=200)
    description = models.TextField("Описание", blank=True)
    image = models.ImageField(
        "Фотография",
        upload_to="products/%Y/%m/",
        blank=True,
        validators=[validate_image_size],
        help_text="JPEG, PNG или WebP, не больше 5 МБ.",
    )
    price = models.DecimalField(
        "Цена, BYN",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    stock = models.PositiveIntegerField("Остаток", default=0)
    is_active = models.BooleanField("Показывать на сайте", default=True)
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Товар"
        verbose_name_plural = "Товары"

    def __str__(self):
        return self.name
