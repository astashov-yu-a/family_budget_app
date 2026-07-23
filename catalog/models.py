from django.db import models


class Category(models.Model):
    name = models.CharField('Название', max_length=100, unique=True)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['name']

    def __str__(self):
        return self.name


class Subcategory(models.Model):
    name = models.CharField('Название', max_length=100)
    category = models.ForeignKey(
        Category, verbose_name='Категория',
        on_delete=models.PROTECT, related_name='subcategories',
    )

    class Meta:
        verbose_name = 'Подкатегория'
        verbose_name_plural = 'Подкатегории'
        ordering = ['category__name', 'name']
        unique_together = ('category', 'name')

    def __str__(self):
        return f'{self.category.name} / {self.name}'


class Tag(models.Model):
    name = models.CharField('Название', max_length=100, unique=True)

    class Meta:
        verbose_name = 'Тег'
        verbose_name_plural = 'Теги'
        ordering = ['name']

    def __str__(self):
        return self.name


class Place(models.Model):
    name = models.CharField('Название', max_length=150, unique=True)
    is_online = models.BooleanField('Онлайн', default=False)

    class Meta:
        verbose_name = 'Место покупки'
        verbose_name_plural = 'Места покупки'
        ordering = ['name']

    def __str__(self):
        return self.name


class TransportType(models.Model):
    name = models.CharField('Название', max_length=100, unique=True)
    default_price = models.DecimalField(
        'Цена по умолчанию', max_digits=10, decimal_places=2, null=True, blank=True,
    )

    class Meta:
        verbose_name = 'Тип транспорта'
        verbose_name_plural = 'Типы транспорта'
        ordering = ['name']

    def __str__(self):
        return self.name


class PersonalExpenseType(models.Model):
    name = models.CharField('Название', max_length=100, unique=True)

    class Meta:
        verbose_name = 'Тип личных расходов'
        verbose_name_plural = 'Типы личных расходов'
        ordering = ['name']

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField('Название', max_length=200, unique=True)
    category = models.ForeignKey(
        Category, verbose_name='Категория',
        on_delete=models.PROTECT, related_name='products',
    )
    subcategory = models.ForeignKey(
        Subcategory, verbose_name='Подкатегория',
        on_delete=models.PROTECT, related_name='products',
        null=True, blank=True,
    )
    tags = models.ManyToManyField(Tag, verbose_name='Теги', blank=True, related_name='products')

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['name']

    def __str__(self):
        return self.name
