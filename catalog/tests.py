from django.db import IntegrityError
from django.db.models import ProtectedError
from django.test import Client, TestCase

from records.models import Purchase, PurchaseItem

from .models import Category, Place, Product, Subcategory, Tag, TransportType


class SeedDataTests(TestCase):
    def test_seed_categories_created_by_migration(self):
        self.assertEqual(Category.objects.count(), 3)
        self.assertTrue(Category.objects.filter(name='Продукты').exists())
        self.assertTrue(Category.objects.filter(name='Бытовая химия').exists())
        self.assertTrue(Category.objects.filter(name='Личные расходы').exists())

    def test_seed_subcategories_created_by_migration(self):
        self.assertEqual(Subcategory.objects.count(), 12)
        products = Category.objects.get(name='Продукты')
        self.assertEqual(products.subcategories.count(), 9)

    def test_seed_transport_types_created_by_migration(self):
        names = set(TransportType.objects.values_list('name', flat=True))
        self.assertEqual(names, {'такси', 'метро', 'автобус', 'бензин'})


class UniquenessTests(TestCase):
    def test_category_name_unique(self):
        Category.objects.create(name='Уникальная')
        with self.assertRaises(IntegrityError):
            Category.objects.create(name='Уникальная')

    def test_place_name_unique(self):
        Place.objects.create(name='Магазин')
        with self.assertRaises(IntegrityError):
            Place.objects.create(name='Магазин')


class DeletionProtectionTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Тестовая категория')
        self.place = Place.objects.create(name='Тестовое место')
        self.product = Product.objects.create(name='Тестовый товар', category=self.category)

    def test_cannot_delete_category_used_by_product(self):
        with self.assertRaises(ProtectedError):
            self.category.delete()

    def test_can_delete_unused_category(self):
        unused = Category.objects.create(name='Неиспользуемая')
        unused.delete()
        self.assertFalse(Category.objects.filter(name='Неиспользуемая').exists())

    def test_cannot_delete_place_used_by_purchase(self):
        purchase = Purchase.objects.create(date='2026-01-01', place=self.place)
        PurchaseItem.objects.create(purchase=purchase, product=self.product, quantity=1, price=10)
        with self.assertRaises(ProtectedError):
            self.place.delete()

    def test_settings_delete_view_blocks_used_category(self):
        client = Client()
        response = client.post(
            f'/settings/categories/{self.category.id}/delete/',
            HTTP_HX_REQUEST='true',
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Category.objects.filter(id=self.category.id).exists())

    def test_settings_delete_view_removes_unused_tag(self):
        tag = Tag.objects.create(name='Неиспользуемый тег')
        client = Client()
        response = client.post(f'/settings/tags/{tag.id}/delete/', HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Tag.objects.filter(id=tag.id).exists())


class SettingsViewTests(TestCase):
    def test_settings_index_renders(self):
        client = Client()
        response = client.get('/settings/')
        self.assertEqual(response.status_code, 200)

    def test_add_category_via_settings(self):
        client = Client()
        response = client.post('/settings/categories/add/', {'name': 'Новая категория'}, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Category.objects.filter(name='Новая категория').exists())

    def test_product_search_returns_matches(self):
        category = Category.objects.create(name='Поиск')
        Product.objects.create(name='Молоко деревенское', category=category)
        client = Client()
        response = client.get('/products/search/', {'item_product': 'молоко'}, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Молоко деревенское', response.content.decode('utf-8'))
