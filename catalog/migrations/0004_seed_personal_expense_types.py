from django.db import migrations

PERSONAL_EXPENSE_TYPES = ['Спортзал', 'Тренер', 'Учеба']


def seed_data(apps, schema_editor):
    PersonalExpenseType = apps.get_model('catalog', 'PersonalExpenseType')
    for name in PERSONAL_EXPENSE_TYPES:
        PersonalExpenseType.objects.get_or_create(name=name)


def unseed_data(apps, schema_editor):
    PersonalExpenseType = apps.get_model('catalog', 'PersonalExpenseType')
    PersonalExpenseType.objects.filter(name__in=PERSONAL_EXPENSE_TYPES).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0003_personalexpensetype'),
    ]

    operations = [
        migrations.RunPython(seed_data, unseed_data),
    ]
