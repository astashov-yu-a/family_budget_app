from calendar import monthrange
from dataclasses import dataclass
from datetime import date as date_type
from decimal import Decimal

from django.db.models import Sum

from .models import (
    Cinema, Income, PersonalExpense, Purchase, PurchaseItem, Restaurant, Transport,
)

ENTRY_TYPES = ['purchase', 'transport', 'personal_expense', 'restaurant', 'cinema', 'income']

ENTRY_TYPE_LABELS = {
    'purchase': 'Покупка',
    'transport': 'Транспорт',
    'personal_expense': 'Личные расходы',
    'restaurant': 'Ресторан',
    'cinema': 'Кино',
    'income': 'Приход',
}

EXPENSE_TYPES = ['purchase', 'transport', 'personal_expense', 'restaurant', 'cinema']


@dataclass
class EntryRow:
    type: str
    type_label: str
    id: int
    date: date_type
    title: str
    amount: Decimal
    created_at: object


_SIMPLE_MODEL_MAP = {
    'transport': (Transport, lambda o: str(o.type)),
    'personal_expense': (PersonalExpense, lambda o: str(o.type)),
    'restaurant': (Restaurant, lambda o: o.name),
    'cinema': (Cinema, lambda o: o.name),
    'income': (Income, lambda o: o.name),
}


def get_unified_entries(date_from=None, date_to=None, entry_types=None, category_id=None):
    """Собирает записи всех типов в единый хронологический список.

    Если задан category_id, в выборку попадают только покупки, содержащие
    товар этой категории — остальные типы записей категории не имеют.
    """
    types = entry_types or ENTRY_TYPES
    rows = []

    if 'purchase' in types:
        qs = Purchase.objects.select_related('place')
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        if category_id:
            qs = qs.filter(items__product__category_id=category_id).distinct()
        for purchase in qs:
            rows.append(EntryRow(
                'purchase', ENTRY_TYPE_LABELS['purchase'], purchase.id, purchase.date,
                str(purchase.place), purchase.total_amount, purchase.created_at,
            ))

    if category_id:
        rows.sort(key=lambda r: (r.date, r.created_at), reverse=True)
        return rows

    for type_key, (model, title_fn) in _SIMPLE_MODEL_MAP.items():
        if type_key not in types:
            continue
        qs = model.objects.all()
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        for obj in qs:
            rows.append(EntryRow(
                type_key, ENTRY_TYPE_LABELS[type_key], obj.id, obj.date,
                title_fn(obj), obj.amount, obj.created_at,
            ))

    rows.sort(key=lambda r: (r.date, r.created_at), reverse=True)
    return rows


def get_single_entry_row(entry_type, pk):
    if entry_type == 'purchase':
        purchase = Purchase.objects.select_related('place').get(pk=pk)
        return EntryRow(
            'purchase', ENTRY_TYPE_LABELS['purchase'], purchase.id, purchase.date,
            str(purchase.place), purchase.total_amount, purchase.created_at,
        )
    model, title_fn = _SIMPLE_MODEL_MAP[entry_type]
    obj = model.objects.get(pk=pk)
    return EntryRow(
        entry_type, ENTRY_TYPE_LABELS[entry_type], obj.id, obj.date,
        title_fn(obj), obj.amount, obj.created_at,
    )


def _sum(qs, field='amount'):
    total = qs.aggregate(total=Sum(field))['total'] or Decimal('0')
    return total.quantize(Decimal('0.01'))


def get_current_month_balance():
    today = date_type.today()
    start = today.replace(day=1)
    end = today.replace(day=monthrange(today.year, today.month)[1])

    income = _sum(Income.objects.filter(date__gte=start, date__lte=end))
    expenses = Decimal('0')
    for model in (Transport, PersonalExpense, Restaurant, Cinema):
        expenses += _sum(model.objects.filter(date__gte=start, date__lte=end))
    expenses += _sum(
        PurchaseItem.objects.filter(purchase__date__gte=start, purchase__date__lte=end),
        field='price',
    )
    return income - expenses
