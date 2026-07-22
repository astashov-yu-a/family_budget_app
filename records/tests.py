from datetime import date
from decimal import Decimal

from django.test import Client, TestCase

from catalog.models import Category, Place, Product

from .models import Cinema, Income, Purchase, PurchaseItem, Restaurant
from .services import get_current_month_balance, get_unified_entries


class PurchaseTotalTests(TestCase):
    def test_total_amount_sums_items(self):
        category = Category.objects.create(name='Категория')
        place = Place.objects.create(name='Место')
        product = Product.objects.create(name='Товар', category=category)
        purchase = Purchase.objects.create(date=date(2026, 1, 5), place=place)
        PurchaseItem.objects.create(purchase=purchase, product=product, quantity=1, price=Decimal('49.90'))
        PurchaseItem.objects.create(purchase=purchase, product=product, quantity=2, price=Decimal('20.10'))
        self.assertEqual(purchase.total_amount, Decimal('70.00'))

    def test_total_amount_zero_without_items(self):
        place = Place.objects.create(name='Место без товаров')
        purchase = Purchase.objects.create(date=date(2026, 1, 5), place=place)
        self.assertEqual(purchase.total_amount, Decimal('0'))


class RecordSaveViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name='Продукты Теста')

    def test_save_purchase_creates_place_product_and_items(self):
        response = self.client.post('/records/save/', {
            'entry_type': 'purchase',
            'pk': '',
            'date': '2026-02-10',
            'place': '__new__',
            'new_place_name': 'Новый магазин',
            'item_product': ['Хлеб'],
            'item_product_id': [''],
            'item_category': [str(self.category.id)],
            'item_subcategory': [''],
            'item_tags_text': [''],
            'item_quantity': ['1'],
            'item_price': ['55.00'],
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get('HX-Trigger'), 'recordSaved')
        purchase = Purchase.objects.get(place__name='Новый магазин')
        self.assertEqual(purchase.items.count(), 1)
        self.assertEqual(purchase.total_amount, Decimal('55.00'))

    def test_save_purchase_without_items_fails(self):
        place = Place.objects.create(name='Пустой магазин')
        response = self.client.post('/records/save/', {
            'entry_type': 'purchase',
            'pk': '',
            'date': '2026-02-10',
            'place': str(place.id),
            'item_product': [''],
            'item_product_id': [''],
            'item_category': [''],
            'item_subcategory': [''],
            'item_tags_text': [''],
            'item_quantity': [''],
            'item_price': [''],
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.get('HX-Trigger'))
        self.assertFalse(Purchase.objects.filter(place=place).exists())

    def test_edit_purchase_replaces_items(self):
        place = Place.objects.create(name='Магазин ред.')
        product = Product.objects.create(name='Молоко ред.', category=self.category)
        purchase = Purchase.objects.create(date=date(2026, 2, 1), place=place)
        PurchaseItem.objects.create(purchase=purchase, product=product, quantity=1, price=Decimal('10.00'))

        response = self.client.post('/records/save/', {
            'entry_type': 'purchase',
            'pk': str(purchase.id),
            'date': '2026-02-02',
            'place': str(place.id),
            'item_product': ['Молоко ред.'],
            'item_product_id': [str(product.id)],
            'item_category': [str(self.category.id)],
            'item_subcategory': [''],
            'item_tags_text': [''],
            'item_quantity': ['3'],
            'item_price': ['30.00'],
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        purchase.refresh_from_db()
        self.assertEqual(purchase.date, date(2026, 2, 2))
        self.assertEqual(purchase.items.count(), 1)
        self.assertEqual(purchase.total_amount, Decimal('30.00'))

    def test_save_income(self):
        response = self.client.post('/records/save/', {
            'entry_type': 'income',
            'pk': '',
            'date': '2026-02-10',
            'amount': '1000',
            'name': 'Приход теста',
            'comment': '',
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Income.objects.filter(name='Приход теста').exists())


class RecordDeleteTests(TestCase):
    def test_delete_income_removes_record(self):
        income = Income.objects.create(date=date(2026, 1, 1), amount=Decimal('100'), name='Удаляемый')
        client = Client()
        response = client.delete(f'/records/income/{income.id}/delete/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get('HX-Trigger'), 'recordSaved')
        self.assertFalse(Income.objects.filter(id=income.id).exists())


class UnifiedEntriesTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Категория списка')
        self.place = Place.objects.create(name='Место списка')
        self.product = Product.objects.create(name='Товар списка', category=self.category)
        self.other_category = Category.objects.create(name='Другая категория')

    def test_ordering_newest_first(self):
        Income.objects.create(date=date(2026, 1, 1), amount=10, name='Старый')
        Income.objects.create(date=date(2026, 1, 5), amount=20, name='Новый')
        entries = get_unified_entries()
        self.assertEqual(entries[0].title, 'Новый')
        self.assertEqual(entries[1].title, 'Старый')

    def test_category_filter_excludes_non_purchase_entries(self):
        purchase = Purchase.objects.create(date=date(2026, 1, 1), place=self.place)
        PurchaseItem.objects.create(purchase=purchase, product=self.product, quantity=1, price=Decimal('10'))
        Income.objects.create(date=date(2026, 1, 1), amount=100, name='Доход')
        Restaurant.objects.create(date=date(2026, 1, 1), name='Кафе', amount=Decimal('200'))

        entries = get_unified_entries(category_id=self.category.id)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].type, 'purchase')

    def test_category_filter_matches_only_relevant_purchases(self):
        other_product = Product.objects.create(name='Товар другой категории', category=self.other_category)
        matching_purchase = Purchase.objects.create(date=date(2026, 1, 1), place=self.place)
        PurchaseItem.objects.create(purchase=matching_purchase, product=self.product, quantity=1, price=Decimal('10'))
        non_matching_purchase = Purchase.objects.create(date=date(2026, 1, 2), place=self.place)
        PurchaseItem.objects.create(purchase=non_matching_purchase, product=other_product, quantity=1, price=Decimal('5'))

        entries = get_unified_entries(category_id=self.category.id)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].id, matching_purchase.id)


class MonthBalanceTests(TestCase):
    def test_balance_is_income_minus_expenses(self):
        today = date.today()
        Income.objects.create(date=today, amount=Decimal('1000'), name='Зарплата')
        Cinema.objects.create(date=today, name='Кино', amount=Decimal('300'))
        Restaurant.objects.create(date=today, name='Кафе', amount=Decimal('200'))
        balance = get_current_month_balance()
        self.assertEqual(balance, Decimal('500.00'))
