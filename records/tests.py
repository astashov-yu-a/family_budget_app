from datetime import date
from decimal import Decimal

from django.test import Client, TestCase

from catalog.models import (
    Category, PersonalExpenseType, Place, Product, Subcategory, TransportType,
)

from .models import Cinema, Income, PersonalExpense, Purchase, PurchaseItem, Restaurant, Transport
from .services import get_current_month_balance, get_unified_entries
from .templatetags.records_extras import trim_zeros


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

    def test_edit_purchase_assigns_subcategory_to_existing_product(self):
        place = Place.objects.create(name='Магазин подкат.')
        subcategory = Subcategory.objects.create(name='Подкатегория ред.', category=self.category)
        product = Product.objects.create(name='Товар без подкатегории', category=self.category)
        purchase = Purchase.objects.create(date=date(2026, 2, 1), place=place)
        PurchaseItem.objects.create(purchase=purchase, product=product, quantity=1, price=Decimal('10.00'))

        response = self.client.post('/records/save/', {
            'entry_type': 'purchase',
            'pk': str(purchase.id),
            'date': '2026-02-01',
            'place': str(place.id),
            'item_product': ['Товар без подкатегории'],
            'item_product_id': [str(product.id)],
            'item_category': [str(self.category.id)],
            'item_subcategory': [str(subcategory.id)],
            'item_tags_text': [''],
            'item_quantity': ['1'],
            'item_price': ['10.00'],
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        product.refresh_from_db()
        self.assertEqual(product.subcategory, subcategory)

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

    def test_balance_includes_personal_expenses(self):
        today = date.today()
        expense_type = PersonalExpenseType.objects.create(name='Спортзал теста')
        Income.objects.create(date=today, amount=Decimal('1000'), name='Зарплата')
        PersonalExpense.objects.create(date=today, type=expense_type, amount=Decimal('400'))
        balance = get_current_month_balance()
        self.assertEqual(balance, Decimal('600.00'))


class TrimZerosFilterTests(TestCase):
    def test_strips_trailing_fractional_zeros(self):
        self.assertEqual(trim_zeros(Decimal('0.500')), Decimal('0.5'))

    def test_whole_number_shows_no_decimals(self):
        self.assertEqual(trim_zeros(Decimal('1.000')), Decimal('1'))

    def test_large_multiple_of_ten_not_scientific(self):
        self.assertEqual(trim_zeros(Decimal('10.000')), Decimal('10'))

    def test_empty_value_returns_empty_string(self):
        self.assertEqual(trim_zeros(''), '')
        self.assertEqual(trim_zeros(None), '')


class PurchaseCommentTests(TestCase):
    def test_save_purchase_stores_comment(self):
        category = Category.objects.create(name='Категория с комментарием')
        place = Place.objects.create(name='Место с комментарием')
        client = Client()
        response = client.post('/records/save/', {
            'entry_type': 'purchase', 'pk': '', 'date': '2026-03-01', 'place': str(place.id),
            'item_product': ['Хлеб'], 'item_product_id': [''],
            'item_category': [str(category.id)], 'item_subcategory': [''], 'item_tags_text': [''],
            'item_quantity': ['1'], 'item_price': ['50'],
            'comment': 'Оплата картой',
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        purchase = Purchase.objects.get(place=place)
        self.assertEqual(purchase.comment, 'Оплата картой')

    def test_edit_purchase_preserves_comment_in_form(self):
        place = Place.objects.create(name='Место для редактирования')
        purchase = Purchase.objects.create(date=date(2026, 3, 1), place=place, comment='Старый комментарий')
        client = Client()
        response = client.get(f'/records/purchase/{purchase.id}/edit/')
        self.assertContains(response, 'Старый комментарий')


class PurchaseQuickAddCategoryTests(TestCase):
    def test_new_product_with_new_category_and_subcategory(self):
        place = Place.objects.create(name='Магазин для нового товара')
        client = Client()
        response = client.post('/records/save/', {
            'entry_type': 'purchase', 'pk': '', 'date': '2026-03-01', 'place': str(place.id),
            'item_product': ['Новый продукт'], 'item_product_id': [''],
            'item_category': ['__new__'], 'item_new_category_name': ['Новая категория теста'],
            'item_subcategory': ['__new__'], 'item_new_subcategory_name': ['Новая подкатегория теста'],
            'item_tags_text': [''],
            'item_quantity': ['1'], 'item_price': ['10'],
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get('HX-Trigger'), 'recordSaved')
        product = Product.objects.get(name='Новый продукт')
        self.assertEqual(product.category.name, 'Новая категория теста')
        self.assertEqual(product.subcategory.name, 'Новая подкатегория теста')

    def test_new_category_without_name_is_an_error(self):
        place = Place.objects.create(name='Магазин ошибки')
        client = Client()
        response = client.post('/records/save/', {
            'entry_type': 'purchase', 'pk': '', 'date': '2026-03-01', 'place': str(place.id),
            'item_product': ['Товар без категории'], 'item_product_id': [''],
            'item_category': ['__new__'], 'item_new_category_name': [''],
            'item_subcategory': [''], 'item_new_subcategory_name': [''],
            'item_tags_text': [''],
            'item_quantity': ['1'], 'item_price': ['10'],
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.get('HX-Trigger'))
        self.assertFalse(Product.objects.filter(name='Товар без категории').exists())


class PersonalExpenseTests(TestCase):
    def setUp(self):
        self.expense_type = PersonalExpenseType.objects.get(name='Спортзал')

    def test_save_personal_expense(self):
        client = Client()
        response = client.post('/records/save/', {
            'entry_type': 'personal_expense', 'pk': '', 'date': '2026-03-01',
            'type': str(self.expense_type.id), 'amount': '1500', 'comment': '',
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get('HX-Trigger'), 'recordSaved')
        self.assertTrue(PersonalExpense.objects.filter(type=self.expense_type, amount=Decimal('1500')).exists())

    def test_appears_in_unified_entries(self):
        PersonalExpense.objects.create(date=date(2026, 3, 1), type=self.expense_type, amount=Decimal('1500'))
        entries = get_unified_entries()
        self.assertTrue(any(e.type == 'personal_expense' for e in entries))

    def test_quick_add_new_type(self):
        client = Client()
        response = client.post('/records/save/', {
            'entry_type': 'personal_expense', 'pk': '', 'date': '2026-03-01',
            'type': '__new__', 'new_type_name': 'Массаж', 'amount': '2000', 'comment': '',
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(PersonalExpenseType.objects.filter(name='Массаж').exists())
        self.assertTrue(PersonalExpense.objects.filter(amount=Decimal('2000')).exists())


class TransportQuantityTests(TestCase):
    def test_save_transport_with_quantity(self):
        transport_type = TransportType.objects.get(name='метро')
        client = Client()
        response = client.post('/records/save/', {
            'entry_type': 'transport', 'pk': '', 'date': '2026-03-01',
            'type': str(transport_type.id), 'quantity': '3', 'amount': '195.00', 'comment': '',
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        transport = Transport.objects.get(type=transport_type, date=date(2026, 3, 1))
        self.assertEqual(transport.quantity, 3)
        self.assertEqual(transport.amount, Decimal('195.00'))

    def test_default_price_exposed_on_type_options(self):
        transport_type = TransportType.objects.get(name='метро')
        transport_type.default_price = Decimal('65.00')
        transport_type.save()
        client = Client()
        response = client.get('/records/add/fields/', {'entry_type': 'transport'})
        self.assertContains(response, 'data-default-price="65.00"')
