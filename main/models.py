# Product Balance Tracking Table
from django.db import models


class TrackingProductsBalance(models.Model):
    TrackID = models.AutoField(primary_key=True)
    Product = models.ForeignKey('Product', on_delete=models.CASCADE)
    QuantityIn = models.IntegerField(default=0)
    QuantityOut = models.IntegerField(default=0)
    Balance = models.IntegerField(default=0)
    Date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Track {self.TrackID} - {self.Product.name}"
# SMS Manager Table


class SMSManager(models.Model):
    Ref = models.AutoField(primary_key=True)
    Customer = models.ForeignKey('Customer', on_delete=models.CASCADE)
    SMSContent = models.TextField()
    Phone = models.CharField(max_length=50)
    Response = models.TextField(null=True, blank=True)
    StatusID = models.IntegerField(default=0)
    ActionDate = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"SMS to {self.Phone} (Ref {self.Ref})"


class Menu(models.Model):
    name = models.CharField(max_length=100)
    url = models.CharField(max_length=255, blank=True)
    icon = models.CharField(max_length=50, blank=True)
    permission_codename = models.CharField(max_length=100, blank=True)
    order = models.PositiveIntegerField(default=0)
    parent = models.ForeignKey(
        'self', null=True, blank=True, related_name='submenus', on_delete=models.CASCADE)

    def __str__(self):
        return self.name


class Supplier(models.Model):
    SupplierID = models.AutoField(primary_key=True)
    SupplierName = models.CharField(max_length=255)
    Tel = models.CharField(max_length=50, blank=True)
    Description = models.TextField(blank=True)

    def __str__(self):
        return self.SupplierName


# Customer Table
class Customer(models.Model):
    CustomerID = models.AutoField(primary_key=True)
    CustomerName = models.CharField(max_length=255)
    Tel = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return self.CustomerName


# Transaction Table
class Transaction(models.Model):
    TransactionID = models.AutoField(primary_key=True)
    Customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    Product = models.ForeignKey(
        'Product', on_delete=models.CASCADE, null=True, blank=True)
    Credit = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)  # Paid
    Debit = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)   # Not paid
    BalanceDue = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)
    PAYMENT_METHOD_CHOICES = [
        ('evc', 'EVC'),
        ('premier', 'Premier'),
        ('jeeb', 'Jeeb'),
        ('edahab', 'Edahab'),
        ('cash', 'Cash'),
        ('ar', 'AR (Post Payment)'),
    ]
    PaymentMethod = models.CharField(
        max_length=20, choices=PAYMENT_METHOD_CHOICES, default='cash')
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Transaction #{self.TransactionID} - {self.Customer.CustomerName}"


class Product(models.Model):
    user = models.ForeignKey('auth.User', null=True, blank=True,
                             on_delete=models.SET_NULL, related_name='created_products')
    last_updated_by = models.ForeignKey(
        'auth.User', null=True, blank=True, on_delete=models.SET_NULL, related_name='updated_products')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    balance = models.PositiveIntegerField(default=0)  # Stock on hand
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


# Purchase models
class Purchase(models.Model):
    user = models.ForeignKey('auth.User', null=True, blank=True,
                             on_delete=models.SET_NULL, related_name='created_purchases')
    last_updated_by = models.ForeignKey(
        'auth.User', null=True, blank=True, on_delete=models.SET_NULL, related_name='updated_purchases')
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT)
    date = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)

    def __str__(self):
        return f"Purchase #{self.id} from {self.supplier.name}"


class PurchaseItem(models.Model):
    user = models.ForeignKey('auth.User', null=True, blank=True,
                             on_delete=models.SET_NULL, related_name='created_purchaseitems')
    last_updated_by = models.ForeignKey(
        'auth.User', null=True, blank=True, on_delete=models.SET_NULL, related_name='updated_purchaseitems')
    purchase = models.ForeignKey(
        Purchase, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.product.name} x {self.quantity} (Purchase #{self.purchase.id})"


# Sales models

class Sale(models.Model):
    last_updated_by = models.ForeignKey(
        'auth.User', null=True, blank=True, on_delete=models.SET_NULL, related_name='updated_sales')
    user = models.ForeignKey('auth.User', null=True,
                             blank=True, on_delete=models.SET_NULL)
    TRANSACTION_TYPE_CHOICES = [
        ('cash', 'Cash'),
        ('rent', 'Rent'),
    ]
    PAYMENT_METHOD_CHOICES = [
        ('evc', 'EVC'),
        ('premier', 'Premier'),
        ('jeeb', 'Jeeb'),
        ('edahab', 'Edahab'),
        ('cash', 'Cash'),
        ('ar', 'AR (Post Payment)'),
    ]
    date = models.DateTimeField(auto_now_add=True)
    customer_name = models.CharField(max_length=255, blank=True)
    customer_tel = models.CharField(max_length=50, blank=True)
    transaction_type = models.CharField(
        max_length=10, choices=TRANSACTION_TYPE_CHOICES, default='cash')
    payment_method = models.CharField(
        max_length=20, choices=PAYMENT_METHOD_CHOICES, default='cash')
    total_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=0)

    def __str__(self):
        return f"Sale #{self.id} - {self.date.strftime('%Y-%m-%d %H:%M')}"


class SaleItem(models.Model):
    user = models.ForeignKey('auth.User', null=True, blank=True,
                             on_delete=models.SET_NULL, related_name='created_saleitems')
    last_updated_by = models.ForeignKey(
        'auth.User', null=True, blank=True, on_delete=models.SET_NULL, related_name='updated_saleitems')
    sale = models.ForeignKey(Sale, related_name='items',
                             on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.product.name} x {self.quantity} (Sale #{self.sale.id})"
