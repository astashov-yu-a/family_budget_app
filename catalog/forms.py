from django import forms

from .models import (
    Category, PersonalExpenseType, Place, Product, Subcategory, Tag, TransportType,
)


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название категории'}),
        }


class SubcategoryForm(forms.ModelForm):
    class Meta:
        model = Subcategory
        fields = ['name', 'category']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название подкатегории'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
        }


class TagForm(forms.ModelForm):
    class Meta:
        model = Tag
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название тега'}),
        }


class PlaceForm(forms.ModelForm):
    class Meta:
        model = Place
        fields = ['name', 'is_online']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название места'}),
            'is_online': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class TransportTypeForm(forms.ModelForm):
    class Meta:
        model = TransportType
        fields = ['name', 'default_price']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Тип транспорта'}),
            'default_price': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.01', 'min': '0', 'placeholder': 'Цена по умолчанию',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['default_price'].required = False


class PersonalExpenseTypeForm(forms.ModelForm):
    class Meta:
        model = PersonalExpenseType
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Тип личных расходов'}),
        }


def _find_tag_casefold(name):
    target = name.casefold()
    return next((tag for tag in Tag.objects.all() if tag.name.casefold() == target), None)


class ProductForm(forms.ModelForm):
    tags_text = forms.CharField(
        label='Теги', required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'через запятую'}),
    )

    class Meta:
        model = Product
        fields = ['name', 'category', 'subcategory']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название товара'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'subcategory': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['subcategory'].required = False
        if self.instance.pk:
            self.fields['tags_text'].initial = ', '.join(
                self.instance.tags.values_list('name', flat=True)
            )

    def save(self, commit=True):
        instance = super().save(commit=commit)
        if commit:
            self._sync_tags(instance)
        return instance

    def _sync_tags(self, instance):
        names = [n.strip() for n in self.cleaned_data.get('tags_text', '').split(',') if n.strip()]
        tags = [(_find_tag_casefold(name) or Tag.objects.create(name=name)) for name in names]
        instance.tags.set(tags)
