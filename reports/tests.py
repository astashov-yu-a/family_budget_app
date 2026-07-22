import csv
import io
from datetime import date
from decimal import Decimal

from django.test import Client, TestCase

from catalog.models import Category, Place, Product
from records.models import Income, Purchase, PurchaseItem, Restaurant

from . import services


class ResolvePeriodTests(TestCase):
    def test_this_month_preset(self):
        start, end = services.resolve_period('this_month')
        today = date.today()
        self.assertEqual(start.month, today.month)
        self.assertEqual(start.day, 1)
        self.assertEqual(end.month, today.month)

    def test_custom_preset_uses_given_dates(self):
        start, end = services.resolve_period('custom', '2026-01-10', '2026-01-20')
        self.assertEqual(start, date(2026, 1, 10))
        self.assertEqual(end, date(2026, 1, 20))


class CategoryBreakdownTests(TestCase):
    def test_category_breakdown_sums_purchase_items(self):
        category = Category.objects.create(name='Отчётная категория')
        subcategory = category.subcategories.create(name='Подкатегория')
        place = Place.objects.create(name='Место отчёта')
        product = Product.objects.create(name='Товар отчёта', category=category, subcategory=subcategory)
        purchase = Purchase.objects.create(date=date(2026, 3, 5), place=place)
        PurchaseItem.objects.create(purchase=purchase, product=product, quantity=1, price=Decimal('150.00'))

        data = services.category_breakdown(date(2026, 3, 1), date(2026, 3, 31))
        entry = next(c for c in data if c['id'] == category.id)
        self.assertEqual(entry['total'], 150.0)
        self.assertEqual(entry['subcategories'][0]['name'], 'Подкатегория')
        self.assertEqual(entry['subcategories'][0]['total'], 150.0)


class MonthlyBalanceServiceTests(TestCase):
    def test_monthly_balance_combines_income_and_expenses(self):
        Income.objects.create(date=date(2026, 4, 1), amount=Decimal('1000'), name='Доход')
        Restaurant.objects.create(date=date(2026, 4, 2), name='Кафе', amount=Decimal('300'))

        data = services.monthly_balance(date(2026, 4, 1), date(2026, 4, 30))
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['income'], 1000.0)
        self.assertEqual(data[0]['expenses'], 300.0)
        self.assertEqual(data[0]['balance'], 700.0)


class ReportsViewTests(TestCase):
    def test_reports_index_renders(self):
        client = Client()
        response = client.get('/reports/')
        self.assertEqual(response.status_code, 200)

    def test_reports_htmx_partial(self):
        client = Client()
        response = client.get('/reports/', {'preset': 'this_year'}, HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b'<nav class="navbar', response.content)


class ExportViewTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name='Экспорт категория')
        place = Place.objects.create(name='Место экспорта')
        product = Product.objects.create(name='Товар экспорта', category=category)
        purchase = Purchase.objects.create(date=date(2026, 5, 1), place=place)
        PurchaseItem.objects.create(purchase=purchase, product=product, quantity=2, price=Decimal('80.00'))
        Income.objects.create(date=date(2026, 5, 2), amount=Decimal('500'), name='Доход экспорта')

    def test_export_flat_csv_contains_rows(self):
        client = Client()
        response = client.get('/export/download/', {'dataset': 'flat', 'format': 'csv'})
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8-sig')
        rows = list(csv.reader(io.StringIO(content)))
        self.assertEqual(rows[0], ['Дата', 'Тип записи', 'Место/название', 'Итоговая сумма', 'Комментарий'])
        self.assertEqual(len(rows), 3)  # header + purchase + income

    def test_export_product_detail_xlsx(self):
        client = Client()
        response = client.get('/export/download/', {'dataset': 'products', 'format': 'xlsx'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get('Content-Type'),
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
