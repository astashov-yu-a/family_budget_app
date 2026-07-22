from django.db import migrations

CATEGORIES = ['Продукты', 'Бытовая химия', 'Личные расходы']

SUBCATEGORIES = {
    'Продукты': [
        'Молочка', 'Сыр', 'Вода', 'Крупы', 'Овощи',
        'Фрукты', 'Мясо', 'Колбаса', 'Заморозка',
    ],
    'Бытовая химия': ['Гигиена'],
    'Личные расходы': ['Учёба Юры', 'Спортзал Кати'],
}

TRANSPORT_TYPES = ['такси', 'метро', 'автобус', 'бензин']


def seed_data(apps, schema_editor):
    Category = apps.get_model('catalog', 'Category')
    Subcategory = apps.get_model('catalog', 'Subcategory')
    TransportType = apps.get_model('catalog', 'TransportType')

    categories = {}
    for name in CATEGORIES:
        categories[name], _ = Category.objects.get_or_create(name=name)

    for category_name, subcategory_names in SUBCATEGORIES.items():
        category = categories[category_name]
        for subcategory_name in subcategory_names:
            Subcategory.objects.get_or_create(category=category, name=subcategory_name)

    for name in TRANSPORT_TYPES:
        TransportType.objects.get_or_create(name=name)


def unseed_data(apps, schema_editor):
    Category = apps.get_model('catalog', 'Category')
    TransportType = apps.get_model('catalog', 'TransportType')

    Category.objects.filter(name__in=CATEGORIES).delete()
    TransportType.objects.filter(name__in=TRANSPORT_TYPES).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_data, unseed_data),
    ]
