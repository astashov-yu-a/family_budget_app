from datetime import date
from decimal import Decimal, InvalidOperation

from django.core.paginator import Paginator
from django.http import Http404, HttpResponse, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, render

from catalog.models import (
    Category, PersonalExpenseType, Place, Product, Subcategory, Tag, TransportType,
)

from .forms import CinemaForm, IncomeForm, PersonalExpenseForm, RestaurantForm, TransportForm
from .models import (
    Cinema, Income, PersonalExpense, Purchase, PurchaseItem, Restaurant, Transport,
)
from .services import (
    ENTRY_TYPE_LABELS, ENTRY_TYPES, get_current_month_balance, get_single_entry_row,
    get_unified_entries,
)

FORM_CLASSES = {
    'transport': TransportForm,
    'personal_expense': PersonalExpenseForm,
    'restaurant': RestaurantForm,
    'cinema': CinemaForm,
    'income': IncomeForm,
}
SIMPLE_MODELS = {
    'transport': Transport,
    'personal_expense': PersonalExpense,
    'restaurant': Restaurant,
    'cinema': Cinema,
    'income': Income,
}
ALL_MODELS = {**SIMPLE_MODELS, 'purchase': Purchase}

FIELDS_TEMPLATES = {
    'purchase': 'records/partials/fields_purchase.html',
    'transport': 'records/partials/fields_simple.html',
    'personal_expense': 'records/partials/fields_simple.html',
    'restaurant': 'records/partials/fields_simple.html',
    'cinema': 'records/partials/fields_simple.html',
    'income': 'records/partials/fields_simple.html',
}

# Entry types whose form has a "type" ForeignKey select that supports quick-add
# of a brand-new choice (see fields_simple.html + toggleTypeQuickAdd in app.js).
TYPE_QUICK_ADD_MODELS = {
    'transport': TransportType,
    'personal_expense': PersonalExpenseType,
}


# --------------------------------------------------------------------------
# Главный список записей
# --------------------------------------------------------------------------

def _build_list_context(request):
    date_from = request.GET.get('date_from') or None
    date_to = request.GET.get('date_to') or None
    category_id = request.GET.get('category') or None
    selected_types = request.GET.getlist('type') or None

    entries = get_unified_entries(
        date_from=date_from, date_to=date_to,
        entry_types=selected_types, category_id=category_id,
    )
    paginator = Paginator(entries, 25)
    page_obj = paginator.get_page(request.GET.get('page') or 1)

    return {
        'page_obj': page_obj,
        'categories': Category.objects.all(),
        'entry_type_choices': list(ENTRY_TYPE_LABELS.items()),
        'filters': {
            'date_from': date_from or '',
            'date_to': date_to or '',
            'category': category_id or '',
            'types': selected_types or ENTRY_TYPES,
        },
        'month_balance': get_current_month_balance(),
    }


def record_list(request):
    context = _build_list_context(request)
    if request.headers.get('HX-Request') == 'true':
        return render(request, 'records/partials/list_body.html', context)
    return render(request, 'records/list.html', context)


def record_detail(request, entry_type, pk):
    if entry_type not in ALL_MODELS:
        raise Http404
    entry = get_single_entry_row(entry_type, pk)
    context = {'entry': entry, 'expanded': True}
    if entry_type == 'purchase':
        purchase = get_object_or_404(Purchase.objects.select_related('place'), pk=pk)
        context['detail_items'] = _purchase_detail_rows(purchase)
        context['comment'] = purchase.comment
    else:
        obj = get_object_or_404(ALL_MODELS[entry_type], pk=pk)
        context['comment'] = obj.comment
    return render(request, 'records/partials/entry_row.html', context)


def record_collapse(request, entry_type, pk):
    if entry_type not in ALL_MODELS:
        raise Http404
    entry = get_single_entry_row(entry_type, pk)
    return render(request, 'records/partials/entry_row.html', {'entry': entry, 'expanded': False})


def record_delete(request, entry_type, pk):
    if request.method not in ('POST', 'DELETE'):
        return HttpResponseNotAllowed(['POST', 'DELETE'])
    if entry_type not in ALL_MODELS:
        raise Http404
    obj = get_object_or_404(ALL_MODELS[entry_type], pk=pk)
    obj.delete()
    response = HttpResponse('')
    response['HX-Trigger'] = 'recordSaved'
    return response


def _purchase_detail_rows(purchase):
    rows = []
    items = purchase.items.select_related('product__category', 'product__subcategory').prefetch_related('product__tags')
    for item in items:
        rows.append({
            'product': item.product.name,
            'category': item.product.category.name,
            'subcategory': item.product.subcategory.name if item.product.subcategory else '',
            'tags': ', '.join(tag.name for tag in item.product.tags.all()),
            'quantity': item.quantity,
            'price': item.price,
        })
    return rows


# --------------------------------------------------------------------------
# Модалка добавления/редактирования
# --------------------------------------------------------------------------

def _purchase_fields_context(selected_place_id=None, existing_items=None, comment=''):
    return {
        'places': Place.objects.all(),
        'categories': Category.objects.all(),
        'subcategories': Subcategory.objects.select_related('category').all(),
        'selected_place_id': selected_place_id,
        'existing_items': existing_items,
        'comment': comment,
    }


def _existing_purchase_items(purchase):
    items = []
    qs = purchase.items.select_related('product__category', 'product__subcategory').prefetch_related('product__tags')
    for item in qs:
        items.append({
            'product_name': item.product.name,
            'product_id': item.product.id,
            'category_id': item.product.category_id,
            'subcategory_id': item.product.subcategory_id or '',
            'tags_text': ', '.join(tag.name for tag in item.product.tags.all()),
            'quantity': item.quantity,
            'price': item.price,
        })
    return items


def record_add(request):
    context = {
        'mode': 'add',
        'entry_type': '',
        'pk': '',
        'date_value': date.today().isoformat(),
        'entry_type_choices': ENTRY_TYPE_LABELS.items(),
        'type_fields_template': 'records/partials/fields_empty.html',
    }
    return render(request, 'records/partials/record_form.html', context)


def record_add_fields(request):
    entry_type = request.GET.get('entry_type')
    if entry_type == 'purchase':
        context = _purchase_fields_context()
        return render(request, FIELDS_TEMPLATES['purchase'], context)
    if entry_type in FORM_CLASSES:
        form = FORM_CLASSES[entry_type]()
        return render(request, FIELDS_TEMPLATES[entry_type], {'form': form})
    return render(request, 'records/partials/fields_empty.html', {})


def record_add_item_row(request):
    context = _purchase_fields_context()
    context['item'] = {}
    return render(request, 'records/partials/item_row.html', context)


def record_edit(request, entry_type, pk):
    if entry_type not in ALL_MODELS:
        raise Http404
    if entry_type == 'purchase':
        purchase = get_object_or_404(Purchase.objects.select_related('place'), pk=pk)
        context = _purchase_fields_context(
            selected_place_id=purchase.place_id,
            existing_items=_existing_purchase_items(purchase),
            comment=purchase.comment,
        )
        context.update({
            'mode': 'edit', 'entry_type': 'purchase', 'pk': pk,
            'date_value': purchase.date.isoformat(),
            'entry_type_label': ENTRY_TYPE_LABELS['purchase'],
            'type_fields_template': FIELDS_TEMPLATES['purchase'],
        })
    else:
        obj = get_object_or_404(SIMPLE_MODELS[entry_type], pk=pk)
        form = FORM_CLASSES[entry_type](instance=obj)
        context = {
            'form': form,
            'mode': 'edit', 'entry_type': entry_type, 'pk': pk,
            'date_value': obj.date.isoformat(),
            'entry_type_label': ENTRY_TYPE_LABELS[entry_type],
            'type_fields_template': FIELDS_TEMPLATES[entry_type],
        }
    return render(request, 'records/partials/record_form.html', context)


def _find_by_name_casefold(queryset, name):
    """Case-insensitive lookup that also works for Cyrillic on SQLite, where
    icontains/iexact only case-fold ASCII characters."""
    target = name.casefold()
    return next((obj for obj in queryset if obj.name.casefold() == target), None)


def _assign_tags(product, tags_text):
    for raw in (tags_text or '').split(','):
        name = raw.strip()
        if not name:
            continue
        tag = _find_by_name_casefold(Tag.objects.all(), name) or Tag.objects.create(name=name)
        product.tags.add(tag)


def _resolve_item_category(category_id, new_category_name, errors, index, item_name):
    if category_id == '__new__':
        new_category_name = (new_category_name or '').strip()
        if not new_category_name:
            errors.append(f'Позиция {index + 1} («{item_name}»): укажите название новой категории.')
            return None
        return (
            _find_by_name_casefold(Category.objects.all(), new_category_name)
            or Category.objects.create(name=new_category_name)
        )
    if category_id:
        category = Category.objects.filter(pk=category_id).first()
        if not category:
            errors.append(f'Позиция {index + 1} («{item_name}»): указана некорректная категория.')
        return category
    errors.append(f'Позиция {index + 1} («{item_name}»): для нового товара обязательно укажите категорию.')
    return None


def _resolve_item_subcategory(subcategory_id, new_subcategory_name, category):
    if subcategory_id == '__new__':
        new_subcategory_name = (new_subcategory_name or '').strip()
        if not new_subcategory_name:
            return None
        existing = _find_by_name_casefold(Subcategory.objects.filter(category=category), new_subcategory_name)
        return existing or Subcategory.objects.create(name=new_subcategory_name, category=category)
    if subcategory_id:
        return Subcategory.objects.filter(pk=subcategory_id).first()
    return None


def _parse_decimal(value):
    try:
        result = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return None
    if result <= 0:
        return None
    return result


def _save_purchase(request, pk, record_date):
    errors = []
    place_id = request.POST.get('place')
    new_place_name = request.POST.get('new_place_name', '').strip()
    place = None
    if place_id == '__new__':
        if not new_place_name:
            errors.append('Укажите название нового места покупки.')
        else:
            place, _ = Place.objects.get_or_create(name=new_place_name)
    elif place_id:
        place = Place.objects.filter(pk=place_id).first()
        if not place:
            errors.append('Выберите корректное место покупки.')
    else:
        errors.append('Выберите место покупки.')

    names = request.POST.getlist('item_product')
    product_ids = request.POST.getlist('item_product_id')
    category_ids = request.POST.getlist('item_category')
    subcategory_ids = request.POST.getlist('item_subcategory')
    new_category_names = request.POST.getlist('item_new_category_name')
    new_subcategory_names = request.POST.getlist('item_new_subcategory_name')
    tags_texts = request.POST.getlist('item_tags_text')
    quantities = request.POST.getlist('item_quantity')
    prices = request.POST.getlist('item_price')

    items_data = []
    for i, raw_name in enumerate(names):
        name = raw_name.strip()
        quantity_raw = quantities[i] if i < len(quantities) else ''
        price_raw = prices[i] if i < len(prices) else ''
        if not name and not quantity_raw and not price_raw:
            continue

        if not name:
            errors.append(f'Позиция {i + 1}: не указан товар.')
            continue

        quantity = _parse_decimal(quantity_raw)
        if quantity is None:
            errors.append(f'Позиция {i + 1} («{name}»): некорректное количество.')
        price = _parse_decimal(price_raw)
        if price is None:
            errors.append(f'Позиция {i + 1} («{name}»): некорректная цена.')

        product_id = product_ids[i] if i < len(product_ids) else ''
        category_id = category_ids[i] if i < len(category_ids) else ''
        subcategory_id = subcategory_ids[i] if i < len(subcategory_ids) else ''
        new_category_name = new_category_names[i] if i < len(new_category_names) else ''
        new_subcategory_name = new_subcategory_names[i] if i < len(new_subcategory_names) else ''
        tags_text = tags_texts[i] if i < len(tags_texts) else ''

        product = Product.objects.filter(pk=product_id).first() if product_id else None
        if not product:
            product = _find_by_name_casefold(Product.objects.all(), name)
        if not product:
            category = _resolve_item_category(category_id, new_category_name, errors, i, name)
            if category:
                subcategory = _resolve_item_subcategory(subcategory_id, new_subcategory_name, category)
                product = Product.objects.create(name=name, category=category, subcategory=subcategory)
                _assign_tags(product, tags_text)
        else:
            if tags_text:
                _assign_tags(product, tags_text)
            product_changed = False
            if category_id:
                category = _resolve_item_category(category_id, new_category_name, errors, i, name)
                if category and category.id != product.category_id:
                    product.category = category
                    product_changed = True
            if subcategory_id:
                subcategory = _resolve_item_subcategory(subcategory_id, new_subcategory_name, product.category)
                if subcategory and subcategory.id != product.subcategory_id:
                    product.subcategory = subcategory
                    product_changed = True
            if product_changed:
                product.save()

        if product and quantity is not None and price is not None:
            items_data.append({'product': product, 'quantity': quantity, 'price': price})

    if not items_data:
        errors.append('Добавьте хотя бы одну позицию покупки.')

    if errors:
        return errors

    comment = request.POST.get('comment', '').strip()

    if pk:
        purchase = get_object_or_404(Purchase, pk=pk)
        purchase.date = record_date
        purchase.place = place
        purchase.comment = comment
        purchase.save()
        purchase.items.all().delete()
    else:
        purchase = Purchase.objects.create(date=record_date, place=place, comment=comment)

    for data in items_data:
        PurchaseItem.objects.create(purchase=purchase, **data)

    return []


def _save_simple(request, entry_type, pk, record_date):
    form_class = FORM_CLASSES[entry_type]
    model = SIMPLE_MODELS[entry_type]
    instance = get_object_or_404(model, pk=pk) if pk else model()

    post_data = request.POST
    type_model = TYPE_QUICK_ADD_MODELS.get(entry_type)
    if type_model and request.POST.get('type') == '__new__':
        new_type_name = request.POST.get('new_type_name', '').strip()
        if not new_type_name:
            return ['Укажите название нового типа.']
        type_obj, _ = type_model.objects.get_or_create(name=new_type_name)
        post_data = request.POST.copy()
        post_data['type'] = type_obj.pk

    form = form_class(post_data, instance=instance)
    if not form.is_valid():
        errors = []
        for field, messages in form.errors.items():
            errors.extend(f'{field}: {message}' for message in messages)
        return errors

    obj = form.save(commit=False)
    obj.date = record_date
    obj.save()
    form.save_m2m()
    return []


def record_save(request):
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])

    entry_type = request.POST.get('entry_type')
    pk = request.POST.get('pk') or None
    date_str = request.POST.get('date')
    try:
        record_date = date.fromisoformat(date_str)
    except (TypeError, ValueError):
        record_date = None

    errors = []
    if not entry_type or entry_type not in FIELDS_TEMPLATES:
        errors.append('Выберите тип записи.')
    if not record_date:
        errors.append('Укажите корректную дату.')

    if not errors:
        if entry_type == 'purchase':
            errors = _save_purchase(request, pk, record_date)
        else:
            errors = _save_simple(request, entry_type, pk, record_date)

    if errors:
        context = _build_error_context(request, entry_type, pk, record_date, errors)
        return render(request, 'records/partials/record_form.html', context)

    response = HttpResponse('')
    response['HX-Trigger'] = 'recordSaved'
    return response


def _build_error_context(request, entry_type, pk, record_date, errors):
    date_value = record_date.isoformat() if record_date else (request.POST.get('date') or '')
    mode = 'edit' if pk else 'add'
    context = {
        'mode': mode,
        'entry_type': entry_type or '',
        'pk': pk or '',
        'date_value': date_value,
        'errors': errors,
        'entry_type_choices': ENTRY_TYPE_LABELS.items(),
        'entry_type_label': ENTRY_TYPE_LABELS.get(entry_type, ''),
    }
    if entry_type == 'purchase':
        context.update(_purchase_fields_context(
            selected_place_id=request.POST.get('place'),
            existing_items=_reconstruct_items_from_post(request),
            comment=request.POST.get('comment', ''),
        ))
        context['type_fields_template'] = FIELDS_TEMPLATES['purchase']
    elif entry_type in FORM_CLASSES:
        form = FORM_CLASSES[entry_type](request.POST)
        form.is_valid()
        context['form'] = form
        context['type_fields_template'] = FIELDS_TEMPLATES[entry_type]
    else:
        context['type_fields_template'] = 'records/partials/fields_empty.html'
    return context


def _reconstruct_items_from_post(request):
    names = request.POST.getlist('item_product')
    if not names:
        return None
    product_ids = request.POST.getlist('item_product_id')
    category_ids = request.POST.getlist('item_category')
    subcategory_ids = request.POST.getlist('item_subcategory')
    new_category_names = request.POST.getlist('item_new_category_name')
    new_subcategory_names = request.POST.getlist('item_new_subcategory_name')
    tags_texts = request.POST.getlist('item_tags_text')
    quantities = request.POST.getlist('item_quantity')
    prices = request.POST.getlist('item_price')

    def pick(values, i):
        return values[i] if i < len(values) else ''

    items = []
    for i, name in enumerate(names):
        items.append({
            'product_name': name,
            'product_id': pick(product_ids, i),
            'category_id': pick(category_ids, i),
            'subcategory_id': pick(subcategory_ids, i),
            'new_category_name': pick(new_category_names, i),
            'new_subcategory_name': pick(new_subcategory_names, i),
            'tags_text': pick(tags_texts, i),
            'quantity': pick(quantities, i),
            'price': pick(prices, i),
        })
    return items
