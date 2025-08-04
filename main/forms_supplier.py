from django import forms
from .models import Supplier


class SupplierUpdateForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['SupplierName', 'Tel', 'Description']
