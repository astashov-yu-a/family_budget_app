from decimal import Decimal

from django.db import models
from django.db.models import Sum

from catalog.models import PersonalExpenseType, Place, Product, TransportType


class Purchase(models.Model):
    date = models.DateField('Дата')
    place = models.ForeignKey(Place, verbose_name='Место', on_delete=models.PROTECT, related_name='purchases')
    comment = models.TextField('Комментарий', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Покупка'
        verbose_name_plural = 'Покупки'
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'Покупка в {self.place} от {self.date}'

    @property
    def total_amount(self):
        total = self.items.aggregate(total=Sum('price'))['total'] or Decimal('0')
        return total.quantize(Decimal('0.01'))


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, verbose_name='Товар', on_delete=models.PROTECT, related_name='purchase_items')
    quantity = models.DecimalField('Количество', max_digits=8, decimal_places=3)
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Позиция покупки'
        verbose_name_plural = 'Позиции покупки'

    def __str__(self):
        return f'{self.product} x{self.quantity} = {self.price}'


class Transport(models.Model):
    date = models.DateField('Дата')
    type = models.ForeignKey(TransportType, verbose_name='Тип', on_delete=models.PROTECT, related_name='transport_entries')
    quantity = models.PositiveIntegerField('Количество поездок', default=1)
    amount = models.DecimalField('Сумма', max_digits=10, decimal_places=2)
    comment = models.TextField('Комментарий', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Транспорт'
        verbose_name_plural = 'Транспорт'
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'{self.type} — {self.amount}'


class PersonalExpense(models.Model):
    date = models.DateField('Дата')
    type = models.ForeignKey(
        PersonalExpenseType, verbose_name='Тип',
        on_delete=models.PROTECT, related_name='personal_expense_entries',
    )
    amount = models.DecimalField('Сумма', max_digits=10, decimal_places=2)
    comment = models.TextField('Комментарий', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Личный расход'
        verbose_name_plural = 'Личные расходы'
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'{self.type} — {self.amount}'


class Restaurant(models.Model):
    date = models.DateField('Дата')
    name = models.CharField('Название', max_length=200)
    amount = models.DecimalField('Сумма', max_digits=10, decimal_places=2)
    comment = models.TextField('Комментарий', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Ресторан'
        verbose_name_plural = 'Рестораны'
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'{self.name} — {self.amount}'


class Cinema(models.Model):
    date = models.DateField('Дата')
    name = models.CharField('Название', max_length=200)
    amount = models.DecimalField('Сумма', max_digits=10, decimal_places=2)
    comment = models.TextField('Комментарий', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Кино'
        verbose_name_plural = 'Кино'
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'{self.name} — {self.amount}'


class Income(models.Model):
    date = models.DateField('Дата')
    amount = models.DecimalField('Сумма', max_digits=10, decimal_places=2)
    name = models.CharField('Название', max_length=200)
    comment = models.TextField('Комментарий', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Приход'
        verbose_name_plural = 'Приходы'
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'{self.name} — {self.amount}'
