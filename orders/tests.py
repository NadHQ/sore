from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.models import Product
from orders.models import Order, OrderItem


class OrderAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username="admin-test",
            email="",
            password="test-password",
        )
        product = Product.objects.create(name="Тестовый товар", price=Decimal("5.00"), stock=10)
        order = Order.objects.create(number="123456", total=Decimal("10.00"))
        OrderItem.objects.create(
            order=order,
            product=product,
            product_name=product.name,
            unit_price=product.price,
            quantity=2,
            line_total=Decimal("10.00"),
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_order_list_and_status_filter(self):
        list_url = reverse("admin:orders_order_changelist")
        for url in (list_url, f"{list_url}?status__exact={Order.Status.NEW}"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
