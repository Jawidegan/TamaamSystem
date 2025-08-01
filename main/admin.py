from django.contrib import admin
from .models import Menu, Product, Supplier, Customer, Transaction


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ('name', 'url', 'icon', 'permission_codename', 'order')
    list_editable = ('order',)
    search_fields = ('name', 'url', 'permission_codename')
    ordering = ('order',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'created_at', 'updated_at')
    search_fields = ('name',)
    ordering = ('-created_at',)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('SupplierID', 'SupplierName', 'Tel', 'Description')
    search_fields = ('SupplierName', 'Tel')


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('CustomerID', 'CustomerName', 'Tel')
    search_fields = ('CustomerName', 'Tel')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('TransactionID', 'Customer', 'Product',
                    'Credit', 'Debit', 'BalanceDue', 'date')
    search_fields = ('Customer__CustomerName', 'Product__name')
