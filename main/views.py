from django.utils.dateparse import parse_date
from reportlab.lib.pagesizes import letter, landscape
from reportlab.pdfgen import canvas
import openpyxl
from django.db.models import Sum
from django.db.models import DecimalField, ExpressionWrapper, F, Sum
from django.db import connection
import io
from .forms import SaleForm, SaleItemForm, PurchaseForm, PurchaseItemForm, ProductForm, ProductUpdateForm
from .models import (
    Sale, SaleItem, Purchase, PurchaseItem, Supplier, Product, Menu, Customer, Transaction, TrackingProductsBalance
)
from django.forms import formset_factory
from django.contrib import messages
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.db.models import F, Sum, ExpressionWrapper, DecimalField
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
import datetime
from .forms import PaymentForm
from django.db.models.functions import Coalesce
from django.views.decorators.csrf import csrf_exempt
# Send Customer Notice View


@login_required
def send_customer_notice(request):
    from .models import Customer, SMSManager
    customers = list(Customer.objects.values(
        'CustomerID', 'CustomerName', 'Tel'))
    if request.method == 'POST':
        selected_ids = request.POST.getlist('selected_customers')
        sms_description = request.POST.get('sms_description', '').strip()
        if selected_ids and sms_description:
            for cid in selected_ids:
                customer = Customer.objects.get(pk=cid)
                # Avoid duplicate for same customer and content
                exists = SMSManager.objects.filter(
                    Customer=customer, SMSContent=sms_description, StatusID=0).exists()
                if not exists:
                    SMSManager.objects.create(
                        Customer=customer,
                        SMSContent=sms_description,
                        Phone=customer.Tel,
                        StatusID=0
                    )
            messages.success(
                request, 'Selected customers inserted to SMS Manager.')
        else:
            messages.error(
                request, 'Please select at least one customer and enter SMS description.')
    return render(request, 'main/send_customer_notice.html', {'customers': customers})


@login_required
def product_balance_report(request):
    from .models import TrackingProductsBalance, Product
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    export_type = request.GET.get('export')
    filters = {}
    if start_date:
        filters['Date__gte'] = start_date
    if end_date:
        filters['Date__lte'] = end_date
    qs = TrackingProductsBalance.objects.filter(**filters)
    products = Product.objects.all()
    report_data = []
    for product in products:
        product_entries = qs.filter(Product=product)
        qty_in = product_entries.aggregate(total_in=Sum('QuantityIn'))[
            'total_in'] or 0
        qty_out = product_entries.aggregate(total_out=Sum('QuantityOut'))[
            'total_out'] or 0
        balance = qty_in - qty_out
        report_data.append({
            'ProductID': product.id,
            'ProductName': product.name,
            'QuantityIn': qty_in,
            'QuantityOut': qty_out,
            'Balance': balance,
        })
    if export_type == 'excel':
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Product Balance Report'
        ws.append(['Product ID', 'Product Name',
                  'Quantity In', 'Quantity Out', 'Balance'])
        for row in report_data:
            ws.append([row['ProductID'], row['ProductName'],
                      row['QuantityIn'], row['QuantityOut'], row['Balance']])
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename=product_balance_report.xlsx'
        wb.save(response)
        return response
    elif export_type == 'pdf':
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename=product_balance_report.pdf'
        p = canvas.Canvas(response, pagesize=landscape(letter))
        width, height = landscape(letter)
        y = height - 40
        p.setFont('Helvetica-Bold', 14)
        p.drawString(30, y, 'Product Balance Report')
        y -= 30
        p.setFont('Helvetica-Bold', 11)
        p.drawString(30, y, 'Product ID')
        p.drawString(120, y, 'Product Name')
        p.drawString(320, y, 'Quantity In')
        p.drawString(420, y, 'Quantity Out')
        p.drawString(520, y, 'Balance')
        p.setFont('Helvetica', 10)
        y -= 20
        for row in report_data:
            p.drawString(30, y, str(row['ProductID']))
            p.drawString(120, y, str(row['ProductName']))
            p.drawString(320, y, str(row['QuantityIn']))
            p.drawString(420, y, str(row['QuantityOut']))
            p.drawString(520, y, str(row['Balance']))
            y -= 18
            if y < 40:
                p.showPage()
                y = height - 40
        p.save()
        return response
    return render(request, 'main/product_balance_report.html', {
        'report_data': report_data,
        'start_date': start_date,
        'end_date': end_date,
    })


# SMS Manager Bulk SMS Invoice View


@login_required
def bulk_sms_invoice(request):
    sms_customers = []
    if request.method == 'POST':
        selected_ids = request.POST.getlist('selected_customers')
        from .models import Customer, SMSManager
        if selected_ids:
            for cid in selected_ids:
                customer = Customer.objects.get(pk=cid)
                due_balance = 0
                with connection.cursor() as cursor:
                    cursor.execute('''
                        SELECT COALESCE(SUM(t."Credit"),0)-COALESCE(SUM(t."Debit"),0) AS DueBalance
                        FROM main_transaction t WHERE t."Customer_id"=%s
                    ''', [cid])
                    row = cursor.fetchone()
                    if row:
                        due_balance = row[0]
                sms_content = f"Fadlan macmiil waxaa kugu taagan lacag {due_balance} , soo tuur"
                # Avoid duplicate for same customer and due
                exists = SMSManager.objects.filter(
                    Customer=customer, SMSContent=sms_content, StatusID=0).exists()
                if not exists:
                    SMSManager.objects.create(
                        Customer=customer,
                        SMSContent=sms_content,
                        Phone=customer.Tel,
                        StatusID=0
                    )
            messages.success(
                request, 'Selected customers inserted to SMS Manager.')
    # Query customers with due > 0
    with connection.cursor() as cursor:
        cursor.execute('''
            SELECT c."CustomerID", c."CustomerName", c."Tel", COALESCE(SUM(t."Credit"),0)-COALESCE(SUM(t."Debit"),0) AS DueBalance
            FROM main_transaction t
            LEFT JOIN main_customer c ON c."CustomerID"=t."Customer_id"
            GROUP BY c."CustomerID", c."CustomerName", c."Tel"
            HAVING COALESCE(SUM(t."Credit"),0)-COALESCE(SUM(t."Debit"),0) > 0
        ''')
        rows = cursor.fetchall()
        for row in rows:
            sms_customers.append({
                'CustomerID': row[0],
                'CustomerName': row[1],
                'Tel': row[2],
                'DueBalance': row[3],
            })

    # Export logic
    export_type = request.GET.get('export')
    if export_type == 'excel':
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Bulk SMS Invoice'
        ws.append(['Customer Name', 'Phone', 'Due Balance'])
        for row in sms_customers:
            ws.append([row['CustomerName'], row['Tel'], row['DueBalance']])
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename=bulk_sms_invoice.xlsx'
        wb.save(response)
        return response
    elif export_type == 'pdf':
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename=bulk_sms_invoice.pdf'
        p = canvas.Canvas(response, pagesize=landscape(letter))
        width, height = landscape(letter)
        y = height - 40
        p.setFont('Helvetica-Bold', 14)
        p.drawString(30, y, 'Bulk SMS Invoice')
        y -= 30
        p.setFont('Helvetica-Bold', 11)
        p.drawString(30, y, 'Customer Name')
        p.drawString(230, y, 'Phone')
        p.drawString(430, y, 'Due Balance')
        p.setFont('Helvetica', 10)
        y -= 20
        for row in sms_customers:
            p.drawString(30, y, str(row['CustomerName']))
            p.drawString(230, y, str(row['Tel']))
            p.drawString(430, y, str(row['DueBalance']))
            y -= 18
            if y < 40:
                p.showPage()
                y = height - 40
        p.save()
        return response

    return render(request, 'main/bulk_sms_invoice.html', {'sms_customers': sms_customers})


# Payment Process View


@login_required
def payment_process(request):
    from .models import Customer, Transaction
    customers = Customer.objects.all()
    due_balance = None
    selected_customer = None
    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            customer = form.cleaned_data['customer']
            amount_paid = form.cleaned_data['amount_paid']
            payment_method = form.cleaned_data['payment_method']
            # Calculate due balance with explicit output_field
            agg = Transaction.objects.filter(Customer=customer).aggregate(
                due=ExpressionWrapper(
                    Coalesce(Sum('Credit'), 0, output_field=DecimalField(max_digits=12, decimal_places=2)) -
                    Coalesce(Sum('Debit'), 0, output_field=DecimalField(
                        max_digits=12, decimal_places=2)),
                    output_field=DecimalField(max_digits=12, decimal_places=2)
                )
            )
            due_balance = agg['due'] or 0
            # Store payment as Debit
            Transaction.objects.create(
                Customer=customer,
                Product=None,
                Credit=0,
                Debit=amount_paid,
                BalanceDue=due_balance - amount_paid,
                PaymentMethod=payment_method
            )
            messages.success(
                request, f'Payment of {amount_paid} received for {customer.CustomerName}.')
            return redirect('payment_process')
        else:
            # If customer selected, show due balance
            customer_id = request.POST.get('customer')
            if customer_id:
                selected_customer = Customer.objects.filter(
                    pk=customer_id).first()
                if selected_customer:
                    agg = Transaction.objects.filter(Customer=selected_customer).aggregate(
                        due=ExpressionWrapper(
                            Coalesce(Sum('Credit'), 0, output_field=DecimalField(max_digits=12, decimal_places=2)) -
                            Coalesce(Sum('Debit'), 0, output_field=DecimalField(
                                max_digits=12, decimal_places=2)),
                            output_field=DecimalField(
                                max_digits=12, decimal_places=2)
                        )
                    )
                    due_balance = agg['due'] or 0
    else:
        form = PaymentForm()
        customer_id = request.GET.get('customer')
        if customer_id:
            selected_customer = Customer.objects.filter(pk=customer_id).first()
            if selected_customer:
                agg = Transaction.objects.filter(Customer=selected_customer).aggregate(
                    due=ExpressionWrapper(
                        Coalesce(Sum('Credit'), 0, output_field=DecimalField(max_digits=12, decimal_places=2)) -
                        Coalesce(Sum('Debit'), 0, output_field=DecimalField(
                            max_digits=12, decimal_places=2)),
                        output_field=DecimalField(
                            max_digits=12, decimal_places=2)
                    )
                )
                due_balance = agg['due'] or 0
    return render(request, 'main/payment_process.html', {
        'form': form,
        'customers': customers,
        'due_balance': due_balance,
        'selected_customer': selected_customer,
    })


def sales_entry(request):
    if not request.user.is_authenticated:
        return redirect('login')

    SaleItemFormSet = formset_factory(SaleItemForm, extra=1, can_delete=True)

    if request.method == 'POST':
        sale_form = SaleForm(request.POST)
        formset = SaleItemFormSet(request.POST)
        insufficient_balance = None
        customer_select = request.POST.get('customer_select')
        customer_name = sale_form.cleaned_data.get(
            'customer_name', '').strip() if sale_form.is_valid() else ''
        customer_tel = sale_form.cleaned_data.get(
            'customer_tel', '').strip() if sale_form.is_valid() else ''
        if sale_form.is_valid() and formset.is_valid():
            # Check product balances before processing
            for form in formset:
                if form.cleaned_data and not form.cleaned_data.get('DELETE', False):
                    product = form.cleaned_data['product']
                    quantity = form.cleaned_data['quantity']
                    if product.balance < quantity:
                        insufficient_balance = f"Insufficient balance for product '{product.name}'. Available: {product.balance}, Requested: {quantity}"
                        break
            if insufficient_balance:
                messages.error(request, insufficient_balance)
            else:
                with transaction.atomic():
                    sale = sale_form.save(commit=False)
                    sale.total_amount = 0
                    sale.payment_method = sale_form.cleaned_data.get(
                        'payment_method', 'cash')
                    # Determine customer object and info
                    if customer_select:
                        # Existing customer selected
                        try:
                            customer_obj = Customer.objects.get(
                                pk=customer_select)
                            sale.customer_name = customer_obj.CustomerName
                            sale.customer_tel = customer_obj.Tel
                        except Customer.DoesNotExist:
                            customer_obj = Customer.objects.create(
                                CustomerName=customer_name, Tel=customer_tel)
                            sale.customer_name = customer_name
                            sale.customer_tel = customer_tel
                    else:
                        # New customer
                        customer_obj, _ = Customer.objects.get_or_create(
                            CustomerName=customer_name, Tel=customer_tel)
                        sale.customer_name = customer_name
                        sale.customer_tel = customer_tel
                    sale.user = request.user
                    sale.last_updated_by = request.user
                    sale.save()
                    total = 0
                    for form in formset:
                        if form.cleaned_data and not form.cleaned_data.get('DELETE', False):
                            item = form.save(commit=False)
                            item.sale = sale
                            item.user = request.user
                            item.last_updated_by = request.user
                            item.save()
                            # Update product balance
                            product = item.product
                            product.balance -= item.quantity
                            product.save()
                            # Record in TrackingProductsBalance
                            TrackingProductsBalance.objects.create(
                                Product=product,
                                QuantityIn=0,
                                QuantityOut=item.quantity,
                                Balance=product.balance
                            )
                            total += item.total
                            # Create Transaction record
                            if sale.payment_method == 'ar':
                                # AR: Only Credit, invoice due, not paid
                                Transaction.objects.create(
                                    Customer=customer_obj,
                                    Product=item.product,
                                    Credit=item.total,
                                    Debit=0,
                                    BalanceDue=item.total,
                                    PaymentMethod=sale.payment_method
                                )
                            else:
                                # Other: Credit (invoice) and Debit (payment), so invoice is due and instantly paid
                                Transaction.objects.create(
                                    Customer=customer_obj,
                                    Product=item.product,
                                    Credit=item.total,
                                    Debit=0,
                                    BalanceDue=0,
                                    PaymentMethod=sale.payment_method
                                )
                                Transaction.objects.create(
                                    Customer=customer_obj,
                                    Product=item.product,
                                    Credit=0,
                                    Debit=item.total,
                                    BalanceDue=0,
                                    PaymentMethod=sale.payment_method
                                )
                    sale.total_amount = total
                    sale.save()
                messages.success(request, 'Sale recorded successfully!')
                return redirect('sales_entry')
    else:
        sale_form = SaleForm()
        formset = SaleItemFormSet()

    # Pass products and customers as lists of dicts for JSON serialization in template
    products = list(Product.objects.values('id', 'price'))
    customers = list(Customer.objects.values(
        'CustomerID', 'CustomerName', 'Tel'))
    return render(request, 'main/sales_entry.html', {
        'sale_form': sale_form,
        'formset': formset,
        'products': products,
        'customers': customers,
    })


# Sales Monitoring Report View


@login_required
def sales_monitoring_report(request):
    sales_data = []
    start_date = end_date = None
    export_type = request.GET.get('export')
    if request.method == 'POST' or export_type:
        if export_type:
            start_date = request.GET.get('start_date')
            end_date = request.GET.get('end_date')
        else:
            start_date = request.POST.get('start_date')
            end_date = request.POST.get('end_date')
        if start_date and end_date:
            items = SaleItem.objects.filter(
                sale__date__gte=start_date,
                sale__date__lte=end_date
            ).annotate(
                product_name=F('product__name'),
                profit=ExpressionWrapper(
                    (F('selling_price') - F('unit_price')) * F('quantity'), output_field=DecimalField()),
            )
            sales_data = items
            if export_type == 'excel':
                # Export to Excel
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = 'Sales Report'
                ws.append(['Product Name', 'Quantity', 'Unit Price',
                          'Selling Price', 'Total', 'Profit'])
                for item in sales_data:
                    ws.append([
                        item.product_name,
                        item.quantity,
                        item.unit_price,
                        item.selling_price,
                        item.total,
                        item.profit,
                    ])
                response = HttpResponse(
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                filename = f"sales_report_{start_date}_to_{end_date}.xlsx"
                response['Content-Disposition'] = f'attachment; filename={filename}'
                wb.save(response)
                return response
            elif export_type == 'pdf':
                # Export to PDF
                buffer = io.BytesIO()
                p = canvas.Canvas(buffer, pagesize=landscape(letter))
                p.setFont('Helvetica-Bold', 14)
                p.drawString(
                    30, 550, f"Sales Monitoring Report: {start_date} to {end_date}")
                p.setFont('Helvetica-Bold', 10)
                headers = ['Product Name', 'Quantity', 'Unit Price',
                           'Selling Price', 'Total', 'Profit']
                x = 30
                y = 520
                for i, h in enumerate(headers):
                    p.drawString(x + i*100, y, h)
                p.setFont('Helvetica', 10)
                y -= 20
                for item in sales_data:
                    row = [
                        str(item.product_name),
                        str(item.quantity),
                        f"{item.unit_price}",
                        f"{item.selling_price}",
                        f"{item.total}",
                        f"{item.profit}",
                    ]
                    for i, val in enumerate(row):
                        p.drawString(x + i*100, y, val)
                    y -= 20
                    if y < 40:
                        p.showPage()
                        y = 520
                        p.setFont('Helvetica', 10)
                p.save()
                buffer.seek(0)
                response = HttpResponse(buffer, content_type='application/pdf')
                filename = f"sales_report_{start_date}_to_{end_date}.pdf"
                response['Content-Disposition'] = f'attachment; filename={filename}'
                return response
    return render(request, 'main/sales_monitoring_report.html', {
        'sales_data': sales_data,
        'start_date': start_date,
        'end_date': end_date,
    })


# Supplier and Customer management views (basic stubs)


def supplier_add(request):
    from .forms import SupplierAddForm
    from django.contrib import messages
    if request.method == 'POST':
        form = SupplierAddForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Supplier added successfully!')
            return redirect('supplier_list')
    else:
        form = SupplierAddForm()
    return render(request, 'main/supplier_add.html', {'form': form})


def supplier_list(request):
    suppliers = Supplier.objects.all()
    return render(request, 'main/supplier_list.html', {'suppliers': suppliers})


def customer_add(request):
    return HttpResponse('<h2>Add Customer (To be implemented)</h2>')


def customer_list(request):
    return HttpResponse('<h2>View Customers (To be implemented)</h2>')

# Debt and Reports views


@login_required
def debt(request):
    return render(request, 'main/debt.html')


@login_required
def reports(request):
    return render(request, 'main/reports.html')

# Debt and Reports views


@login_required
def debt(request):
    return render(request, 'main/debt.html')


@login_required
def reports(request):
    return render(request, 'main/reports.html')


def logout_view(request):
    logout(request)
    if 'user_menus' in request.session:
        del request.session['user_menus']
    return redirect('login')


def home(request):
    return render(request, 'main/home.html')


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            # Load menus from DB and store in session cache
            menus = list(Menu.objects.all().order_by('order').values(
                'name', 'url', 'icon', 'permission_codename'))
            request.session['user_menus'] = menus
            return redirect('main_page')
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'main/login.html')


def main_page(request):
    if not request.user.is_authenticated:
        return redirect('login')

    from .models import Product, Sale, Purchase, TrackingProductsBalance
    total_products = Product.objects.count()
    total_sales_amount = Sale.objects.aggregate(
        total=Sum('total_amount'))['total'] or 0
    total_purchase_amount = Purchase.objects.aggregate(
        total=Sum('total_amount'))['total'] or 0
    # Product balance: sum of all product balances (stock on hand)
    product_balance = Product.objects.aggregate(
        total=Sum('balance'))['total'] or 0

    # Get latest 3 sales (with product, amount, user, customer name, tel)
    from django.contrib.auth.models import User
    from .models import SaleItem, Customer
    recent_sales = []
    latest_sales = Sale.objects.order_by('-date')[:3]
    for sale in latest_sales:
        items = sale.items.all()
        for item in items:
            recent_sales.append({
                'date': sale.date,
                'product_name': item.product.name,
                'amount_sold': item.total,
                'user': sale.user.username if sale.user else 'N/A',
                'customer_name': sale.customer_name or 'N/A',
                'customer_tel': sale.customer_tel or 'N/A',
            })
            if len(recent_sales) >= 3:
                break
        if len(recent_sales) >= 3:
            break

    context = {
        'total_products': total_products,
        'total_sales_amount': total_sales_amount,
        'total_purchase_amount': total_purchase_amount,
        'product_balance': product_balance,
        'recent_sales': recent_sales,
    }
    return render(request, 'main/main_page.html', context)


def product_register(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save(commit=False)
            product.user = request.user
            product.last_updated_by = request.user
            product.save()
            messages.success(request, 'Product registered successfully!')
            return redirect('product_list')
    else:
        form = ProductForm()
    return render(request, 'main/product_register.html', {'form': form})


def product_list(request):
    if not request.user.is_authenticated:
        return redirect('login')
    products = Product.objects.all()
    return render(request, 'main/product_list.html', {'products': products})


def product_update(request, pk):
    if not request.user.is_authenticated:
        return redirect('login')
    product = Product.objects.get(pk=pk)
    if request.method == 'POST':
        form = ProductUpdateForm(request.POST, instance=product)
        if form.is_valid():
            product = form.save(commit=False)
            product.last_updated_by = request.user
            product.save()
            messages.success(request, 'Product updated successfully!')
            return redirect('product_list')
    else:
        form = ProductUpdateForm(instance=product)
    return render(request, 'main/product_update.html', {'form': form, 'product': product})


def change_password(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(
                request, 'Your password was successfully updated!')
            return redirect('main_page')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'main/change_password.html', {'form': form})


# Sales entry view


def purchase_entry(request):
    if not request.user.is_authenticated:
        return redirect('login')

    PurchaseItemFormSet = formset_factory(
        PurchaseItemForm, extra=1, can_delete=True)

    if request.method == 'POST':
        purchase_form = PurchaseForm(request.POST)
        formset = PurchaseItemFormSet(request.POST)
        if purchase_form.is_valid() and formset.is_valid():
            with transaction.atomic():
                purchase = purchase_form.save(commit=False)
                purchase.user = request.user
                purchase.last_updated_by = request.user
                purchase.total_amount = 0
                purchase.save()
                total = 0
                for form in formset:
                    if form.cleaned_data and not form.cleaned_data.get('DELETE', False):
                        item = form.save(commit=False)
                        item.purchase = purchase
                        item.user = request.user
                        item.last_updated_by = request.user
                        item.total = item.quantity * item.price
                        item.save()
                        # Update product balance
                        product = item.product
                        product.balance += item.quantity
                        product.save()
                        # Record in TrackingProductsBalance
                        TrackingProductsBalance.objects.create(
                            Product=product,
                            QuantityIn=item.quantity,
                            QuantityOut=0,
                            Balance=product.balance
                        )
                        total += item.total
                purchase.total_amount = total
                purchase.save()
            messages.success(request, 'Purchase recorded and stock updated!')
            return redirect('purchase_entry')
    else:
        purchase_form = PurchaseForm()
        formset = PurchaseItemFormSet()

    products = Product.objects.all()
    suppliers = Supplier.objects.all()
    return render(request, 'main/purchase_entry.html', {
        'purchase_form': purchase_form,
        'formset': formset,
        'products': products,
        'suppliers': suppliers,
    })

    SaleItemFormSet = formset_factory(SaleItemForm, extra=1, can_delete=True)
    suppliers = Supplier.objects.all()
    return render(request, 'main/supplier_list.html', {'suppliers': suppliers})

    if request.method == 'POST':
        sale_form = SaleForm(request.POST)
        formset = SaleItemFormSet(request.POST)
        if sale_form.is_valid() and formset.is_valid():
            with transaction.atomic():
                sale = sale_form.save(commit=False)
                sale.total_amount = 0
                sale.save()
                total = 0
                for form in formset:
                    if form.cleaned_data and not form.cleaned_data.get('DELETE', False):
                        item = form.save(commit=False)
                        item.sale = sale
                        item.save()
                        # Update product balance
                        product = item.product
                        product.balance -= item.quantity
                        product.save()
                        # Record in TrackingProductsBalance
                        TrackingProductsBalance.objects.create(
                            Product=product,
                            QuantityIn=0,
                            QuantityOut=item.quantity,
                            Balance=product.balance
                        )
                        total += item.total
                sale.total_amount = total
                sale.save()
            messages.success(request, 'Sale recorded successfully!')
            return redirect('sales_entry')
    else:
        sale_form = SaleForm()
        formset = SaleItemFormSet()

    # Pass products and prices for JS
    products = Product.objects.all()
    return render(request, 'main/sales_entry.html', {
        'sale_form': sale_form,
        'formset': formset,
        'products': products,
    })
