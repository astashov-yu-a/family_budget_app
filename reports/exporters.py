import csv

import openpyxl
from django.http import HttpResponse

FLAT_HEADERS = ['Дата', 'Тип записи', 'Место/название', 'Итоговая сумма', 'Комментарий']
DETAIL_HEADERS = ['Дата покупки', 'Место', 'Товар', 'Категория', 'Подкатегория', 'Теги', 'Количество', 'Цена']


def flat_row_values(row):
    return [row['date'].strftime('%d.%m.%Y'), row['type'], row['title'], float(row['amount']), row['comment']]


def detail_row_values(row):
    return [
        row['date'].strftime('%d.%m.%Y'), row['place'], row['product'], row['category'],
        row['subcategory'], row['tags'], float(row['quantity']), float(row['price']),
    ]


def export_csv(headers, rows, row_fn, filename):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write('﻿')
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row_fn(row))
    return response


def export_xlsx(headers, rows, row_fn, filename):
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(headers)
    for row in rows:
        sheet.append(row_fn(row))
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    workbook.save(response)
    return response
