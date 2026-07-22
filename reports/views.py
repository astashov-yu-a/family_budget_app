from datetime import date

from django.shortcuts import render

from catalog.models import Category

from . import exporters, services


def _build_context(request):
    preset = request.GET.get('preset', 'this_month')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    start, end = services.resolve_period(preset, date_from, date_to)

    return {
        'presets': services.PRESETS,
        'preset': preset,
        'date_from': start.isoformat(),
        'date_to': end.isoformat(),
        'category_data': services.category_breakdown(start, end),
        'monthly_expenses_data': services.monthly_expenses(start, end),
        'monthly_balance_data': services.monthly_balance(start, end),
        'tag_data': services.tag_breakdown(start, end),
        'entry_type_data': services.entry_type_breakdown(start, end),
        'online_offline_data': services.online_offline_breakdown(start, end),
    }


def reports_index(request):
    context = _build_context(request)
    if request.headers.get('HX-Request') == 'true':
        return render(request, 'reports/partials/reports_body.html', context)
    return render(request, 'reports/index.html', context)


def export_form(request):
    return render(request, 'reports/export.html', {'categories': Category.objects.all()})


def export_download(request):
    date_from = request.GET.get('date_from') or None
    date_to = request.GET.get('date_to') or None
    category_id = request.GET.get('category') or None
    dataset = request.GET.get('dataset', 'flat')
    file_format = request.GET.get('format', 'csv')

    start = date.fromisoformat(date_from) if date_from else date(2000, 1, 1)
    end = date.fromisoformat(date_to) if date_to else date.today()

    if dataset == 'products':
        rows = services.product_detail_export_rows(start, end, category_id)
        headers = exporters.DETAIL_HEADERS
        row_fn = exporters.detail_row_values
        base_name = 'detalizatsiya_po_tovaram'
    else:
        rows = services.flat_export_rows(start, end, category_id)
        headers = exporters.FLAT_HEADERS
        row_fn = exporters.flat_row_values
        base_name = 'spisok_zapisey'

    if file_format == 'xlsx':
        return exporters.export_xlsx(headers, rows, row_fn, f'{base_name}.xlsx')
    return exporters.export_csv(headers, rows, row_fn, f'{base_name}.csv')
