from django.urls import path


from . import views
from .views import product_balance_report
from .views_supplier import supplier_update

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('main/', views.main_page, name='main_page'),
    path('logout/', views.logout_view, name='logout'),
    path('products/register/', views.product_register, name='product_register'),
    path('products/', views.product_list, name='product_list'),
    path('products/update/<int:pk>/', views.product_update, name='product_update'),
    path('settings/change-password/',
         views.change_password, name='change_password'),
    path('sales/new/', views.sales_entry, name='sales_entry'),
    path('purchase/new/', views.purchase_entry, name='purchase_entry'),
    path('debt/', views.debt, name='debt'),
    path('reports/', views.reports, name='reports'),
    path('reports/sales-monitoring/', views.sales_monitoring_report,
         name='sales_monitoring_report'),
    path('reports/product-balance/', product_balance_report,
         name='product_balance_report'),
    path('suppliers/add/', views.supplier_add, name='supplier_add'),
    path('suppliers/', views.supplier_list, name='supplier_list'),
    path('suppliers/update/<int:pk>/', supplier_update, name='supplier_update'),
    path('customers/add/', views.customer_add, name='customer_add'),
    path('customers/', views.customer_list, name='customer_list'),
    path('payments/', views.payment_process, name='payment_process'),
    path('bulk-sms-invoice/', views.bulk_sms_invoice, name='bulk_sms_invoice'),
    path('send-customer-notice/', views.send_customer_notice,
         name='send_customer_notice'),
]
