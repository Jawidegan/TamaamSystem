# Payment form for customer payment process
from .models import Sale, SaleItem, Purchase, PurchaseItem, Supplier
from django import forms
from .models import Product
from django.contrib.auth.forms import PasswordChangeForm
from .models import Customer


class PaymentForm(forms.Form):
    customer = forms.ModelChoiceField(
        queryset=Customer.objects.all(), label='Customer', required=True)
    amount_paid = forms.DecimalField(
        label='Amount Paid', min_value=0.01, decimal_places=2, required=True)
    payment_method = forms.ChoiceField(
        choices=[
            ('evc', 'EVC'),
            ('premier', 'Premier'),
            ('jeeb', 'Jeeb'),
            ('edahab', 'Edahab'),
            ('cash', 'Cash'),
            ('ar', 'AR (Post Payment)'),
        ],
        required=True,
        label='Payment Method'
    )


class SupplierAddForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['SupplierName', 'Tel', 'Description']


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'description', 'price']


class ProductUpdateForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'description', 'price']


# Sales forms


class SaleForm(forms.ModelForm):
    payment_method = forms.ChoiceField(
        choices=[
            ('evc', 'EVC'),
            ('premier', 'Premier'),
            ('jeeb', 'Jeeb'),
            ('edahab', 'Edahab'),
            ('cash', 'Cash'),
            ('ar', 'AR (Post Payment)'),
        ],
        required=True
    )

    class Meta:
        model = Sale
        fields = ['customer_name', 'customer_tel', 'payment_method']


class SaleItemForm(forms.ModelForm):
    class Meta:
        model = SaleItem
        fields = ['product', 'unit_price', 'quantity',
                  'selling_price', 'discount', 'total']
        widgets = {
            'unit_price': forms.NumberInput(attrs={'readonly': 'readonly'}),
            'total': forms.NumberInput(attrs={'readonly': 'readonly'}),
        }


# Purchase forms
class PurchaseForm(forms.ModelForm):
    supplier = forms.ModelChoiceField(
        queryset=Supplier.objects.all(), required=True)

    class Meta:
        model = Purchase
        fields = ['supplier']


class PurchaseItemForm(forms.ModelForm):
    class Meta:
        model = PurchaseItem
        fields = ['product', 'quantity', 'price', 'total']
        widgets = {
            'total': forms.NumberInput(attrs={'readonly': 'readonly'}),
        }
