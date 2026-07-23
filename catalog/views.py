from django.conf import settings
from django.db.models import ProtectedError
from django.http import FileResponse, Http404, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .forms import (
    CategoryForm, PersonalExpenseTypeForm, PlaceForm, ProductForm, SubcategoryForm, TagForm,
    TransportTypeForm,
)
from .models import (
    Category, PersonalExpenseType, Place, Product, Subcategory, Tag, TransportType,
)

REGISTRY = {
    'categories': {'model': Category, 'form': CategoryForm, 'label': 'Категории'},
    'subcategories': {'model': Subcategory, 'form': SubcategoryForm, 'label': 'Подкатегории'},
    'tags': {'model': Tag, 'form': TagForm, 'label': 'Теги'},
    'places': {'model': Place, 'form': PlaceForm, 'label': 'Места покупки'},
    'transport-types': {'model': TransportType, 'form': TransportTypeForm, 'label': 'Типы транспорта'},
    'personal-expense-types': {
        'model': PersonalExpenseType, 'form': PersonalExpenseTypeForm, 'label': 'Типы личных расходов',
    },
    'products': {'model': Product, 'form': ProductForm, 'label': 'Товары'},
}


def get_cfg_or_404(ref):
    if ref not in REGISTRY:
        raise Http404(f'Неизвестный справочник: {ref}')
    return REGISTRY[ref]


def is_used(obj):
    """Generic check: is this reference object referenced by any other record
    (in this app or another) via a FK/M2M relation? Works across apps without
    imports, since Django resolves reverse relations through the apps registry.
    """
    for rel in obj._meta.related_objects:
        accessor = rel.get_accessor_name()
        if not accessor:
            continue
        manager = getattr(obj, accessor, None)
        if manager is None:
            continue
        if manager.exists():
            return True
    return False


def build_items(model):
    return [{'id': obj.pk, 'label': str(obj), 'used': is_used(obj)} for obj in model.objects.all()]


def tab_context(ref, form=None):
    cfg = get_cfg_or_404(ref)
    return {
        'ref': ref,
        'label': cfg['label'],
        'items': build_items(cfg['model']),
        'form': form or cfg['form'](),
    }


def settings_index(request):
    refs = [(slug, cfg['label']) for slug, cfg in REGISTRY.items()]
    first_ref = refs[0][0]
    context = {'refs': refs, 'first_ref': first_ref}
    context.update(tab_context(first_ref))
    return render(request, 'catalog/settings.html', context)


def settings_tab(request, ref):
    return render(request, 'catalog/partials/tab_content.html', tab_context(ref))


def settings_add(request, ref):
    cfg = get_cfg_or_404(ref)
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])
    form = cfg['form'](request.POST)
    if form.is_valid():
        form.save()
        return render(request, 'catalog/partials/tab_content.html', tab_context(ref))
    return render(request, 'catalog/partials/tab_content.html', tab_context(ref, form=form))


def settings_edit(request, ref, pk):
    cfg = get_cfg_or_404(ref)
    obj = get_object_or_404(cfg['model'], pk=pk)
    if request.method == 'POST':
        form = cfg['form'](request.POST, instance=obj)
        if form.is_valid():
            form.save()
            return render(request, 'catalog/partials/tab_content.html', tab_context(ref))
    else:
        form = cfg['form'](instance=obj)
    item = {'id': obj.pk, 'label': str(obj), 'used': is_used(obj)}
    return render(request, 'catalog/partials/edit_row.html', {'ref': ref, 'item': item, 'form': form})


def settings_delete(request, ref, pk):
    cfg = get_cfg_or_404(ref)
    if request.method not in ('POST', 'DELETE'):
        return HttpResponseNotAllowed(['POST', 'DELETE'])
    obj = get_object_or_404(cfg['model'], pk=pk)
    try:
        obj.delete()
    except ProtectedError:
        pass
    return render(request, 'catalog/partials/tab_content.html', tab_context(ref))


def product_search(request):
    query = request.GET.get('item_product', '').strip().casefold()
    products = []
    if query:
        # SQLite's LIKE/icontains only case-folds ASCII, so Cyrillic input like
        # "молоко" would not match "Молоко" — filter in Python instead. The
        # product catalog is small for a personal budget app, so this is fine.
        all_products = (
            Product.objects.select_related('category', 'subcategory').prefetch_related('tags')
        )
        products = [p for p in all_products if query in p.name.casefold()][:10]
    return render(request, 'catalog/partials/product_suggestions.html', {'products': products})


def export_backup(request):
    db_path = settings.DATABASES['default']['NAME']
    filename = f'backup_{timezone.now().strftime("%Y%m%d_%H%M")}.sqlite3'
    return FileResponse(open(db_path, 'rb'), as_attachment=True, filename=filename)
