from django.contrib import admin

from .models import (
    Cinema, Income, PersonalExpense, Purchase, PurchaseItem, Restaurant, Transport,
)


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 1


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ('date', 'place', 'total_amount')
    list_filter = ('place',)
    inlines = [PurchaseItemInline]


@admin.register(Transport)
class TransportAdmin(admin.ModelAdmin):
    list_display = ('date', 'type', 'amount')
    list_filter = ('type',)


@admin.register(PersonalExpense)
class PersonalExpenseAdmin(admin.ModelAdmin):
    list_display = ('date', 'type', 'amount')
    list_filter = ('type',)


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ('date', 'name', 'amount')


@admin.register(Cinema)
class CinemaAdmin(admin.ModelAdmin):
    list_display = ('date', 'name', 'amount')


@admin.register(Income)
class IncomeAdmin(admin.ModelAdmin):
    list_display = ('date', 'name', 'amount')
