from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Sum

from catalog.models import Category
from records.models import (
    Cinema, Income, PersonalExpense, Purchase, PurchaseItem, Restaurant, Transport,
)

PRESETS = [
    ('this_month', 'Этот месяц'),
    ('last_month', 'Прошлый месяц'),
    ('this_year', 'Этот год'),
    ('custom', 'Произвольный период'),
]


def resolve_period(preset, date_from=None, date_to=None):
    today = date.today()
    if preset == 'this_month':
        start = today.replace(day=1)
        end = today.replace(day=monthrange(today.year, today.month)[1])
    elif preset == 'last_month':
        last_day_prev_month = today.replace(day=1) - timedelta(days=1)
        start = last_day_prev_month.replace(day=1)
        end = last_day_prev_month
    elif preset == 'this_year':
        start = today.replace(month=1, day=1)
        end = today.replace(month=12, day=31)
    else:
        try:
            start = date.fromisoformat(date_from) if date_from else today.replace(day=1)
        except ValueError:
            start = today.replace(day=1)
        try:
            end = date.fromisoformat(date_to) if date_to else today
        except ValueError:
            end = today
    return start, end


def category_breakdown(start, end):
    items = (
        PurchaseItem.objects.filter(purchase__date__gte=start, purchase__date__lte=end)
        .select_related('product__category', 'product__subcategory')
    )
    data = {}
    for item in items:
        category = item.product.category
        subcategory = item.product.subcategory
        entry = data.setdefault(category.id, {
            'id': category.id, 'name': category.name, 'total': Decimal('0'), 'subcategories': {},
        })
        entry['total'] += item.price
        sub_key = subcategory.id if subcategory else 0
        sub_name = subcategory.name if subcategory else 'Без подкатегории'
        sub_entry = entry['subcategories'].setdefault(sub_key, {'name': sub_name, 'total': Decimal('0')})
        sub_entry['total'] += item.price

    # категории без покупок за период тоже показываем (с total=0), чтобы список был стабильным
    for category in Category.objects.all():
        data.setdefault(category.id, {'id': category.id, 'name': category.name, 'total': Decimal('0'), 'subcategories': {}})

    result = []
    for entry in data.values():
        result.append({
            'id': entry['id'],
            'name': entry['name'],
            'total': float(entry['total']),
            'subcategories': [
                {'name': s['name'], 'total': float(s['total'])}
                for s in sorted(entry['subcategories'].values(), key=lambda s: -s['total'])
            ],
        })
    result.sort(key=lambda c: -c['total'])
    return result


def monthly_expenses(start, end):
    totals = defaultdict(Decimal)
    for purchase_date, price in PurchaseItem.objects.filter(
        purchase__date__gte=start, purchase__date__lte=end,
    ).values_list('purchase__date', 'price'):
        totals[purchase_date.strftime('%Y-%m')] += price
    for model in (Transport, PersonalExpense, Restaurant, Cinema):
        for entry_date, amount in model.objects.filter(date__gte=start, date__lte=end).values_list('date', 'amount'):
            totals[entry_date.strftime('%Y-%m')] += amount
    return [{'month': month, 'total': float(total)} for month, total in sorted(totals.items())]


def monthly_balance(start, end):
    income_totals = defaultdict(Decimal)
    expense_totals = defaultdict(Decimal)
    for entry_date, amount in Income.objects.filter(date__gte=start, date__lte=end).values_list('date', 'amount'):
        income_totals[entry_date.strftime('%Y-%m')] += amount
    for purchase_date, price in PurchaseItem.objects.filter(
        purchase__date__gte=start, purchase__date__lte=end,
    ).values_list('purchase__date', 'price'):
        expense_totals[purchase_date.strftime('%Y-%m')] += price
    for model in (Transport, PersonalExpense, Restaurant, Cinema):
        for entry_date, amount in model.objects.filter(date__gte=start, date__lte=end).values_list('date', 'amount'):
            expense_totals[entry_date.strftime('%Y-%m')] += amount

    months = sorted(set(income_totals) | set(expense_totals))
    result = []
    for month in months:
        income_total = income_totals[month]
        expense_total = expense_totals[month]
        result.append({
            'month': month,
            'income': float(income_total),
            'expenses': float(expense_total),
            'balance': float(income_total - expense_total),
        })
    return result


def tag_breakdown(start, end):
    items = (
        PurchaseItem.objects.filter(purchase__date__gte=start, purchase__date__lte=end)
        .prefetch_related('product__tags')
    )
    totals = defaultdict(Decimal)
    for item in items:
        tags = list(item.product.tags.all())
        if not tags:
            totals['Без тега'] += item.price
        for tag in tags:
            totals[tag.name] += item.price
    return [
        {'name': name, 'total': float(total)}
        for name, total in sorted(totals.items(), key=lambda kv: -kv[1])
    ]


def entry_type_breakdown(start, end):
    purchase_total = PurchaseItem.objects.filter(
        purchase__date__gte=start, purchase__date__lte=end,
    ).aggregate(total=Sum('price'))['total'] or Decimal('0')
    result = [{'type': 'Покупки', 'total': float(purchase_total)}]
    for label, model in (
        ('Транспорт', Transport), ('Личные расходы', PersonalExpense),
        ('Рестораны', Restaurant), ('Кино', Cinema),
    ):
        total = model.objects.filter(date__gte=start, date__lte=end).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        result.append({'type': label, 'total': float(total)})
    return result


def flat_export_rows(start, end, category_id=None):
    from records.services import get_unified_entries

    entries = get_unified_entries(date_from=start, date_to=end, category_id=category_id)

    ids_by_type = defaultdict(list)
    for entry in entries:
        ids_by_type[entry.type].append(entry.id)

    type_model = {
        'purchase': Purchase, 'transport': Transport, 'personal_expense': PersonalExpense,
        'restaurant': Restaurant, 'cinema': Cinema, 'income': Income,
    }
    comments = {}
    for type_key, ids in ids_by_type.items():
        for obj in type_model[type_key].objects.filter(id__in=ids).values('id', 'comment'):
            comments[(type_key, obj['id'])] = obj['comment']

    return [
        {
            'date': entry.date,
            'type': entry.type_label,
            'title': entry.title,
            'amount': entry.amount,
            'comment': comments.get((entry.type, entry.id), ''),
        }
        for entry in entries
    ]


def product_detail_export_rows(start, end, category_id=None):
    qs = (
        PurchaseItem.objects.filter(purchase__date__gte=start, purchase__date__lte=end)
        .select_related('purchase__place', 'product__category', 'product__subcategory')
        .prefetch_related('product__tags')
    )
    if category_id:
        qs = qs.filter(product__category_id=category_id)

    rows = []
    for item in qs:
        rows.append({
            'date': item.purchase.date,
            'place': str(item.purchase.place),
            'product': item.product.name,
            'category': item.product.category.name,
            'subcategory': item.product.subcategory.name if item.product.subcategory else '',
            'tags': ', '.join(tag.name for tag in item.product.tags.all()),
            'quantity': item.quantity,
            'price': item.price,
        })
    return rows


def online_offline_breakdown(start, end):
    totals = {'online': Decimal('0'), 'offline': Decimal('0')}
    purchases = Purchase.objects.filter(date__gte=start, date__lte=end).select_related('place')
    for purchase in purchases:
        key = 'online' if purchase.place.is_online else 'offline'
        totals[key] += purchase.total_amount
    return {'online': float(totals['online']), 'offline': float(totals['offline'])}
