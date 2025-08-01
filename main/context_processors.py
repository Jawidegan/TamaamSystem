def sidebar_menus(request):
    menus = [
        {
            "name": "Home",
            "icon": "fas fa-house",
            "url": "/main/"
        },
        {
            "name": "Suppliers",
            "icon": "fas fa-truck",
            "submenus": [
                {"name": "Add Supplier", "url": "/suppliers/add/",
                    "icon": "fas fa-plus"},
                {"name": "List of Supplier",
                    "url": "/suppliers/", "icon": "fas fa-list"},
            ]
        },
        {
            "name": "Product",
            "icon": "fas fa-boxes",
            "submenus": [
                {"name": "Register Products", "url": "/products/register/",
                    "icon": "fas fa-plus-square"},
                {"name": "View Products", "url": "/products/", "icon": "fas fa-list"},
            ]
        },
        {
            "name": "Purchase",
            "icon": "fas fa-truck-loading",
            "submenus": [
                {"name": "Purchase Item", "url": "/purchase/new/",
                    "icon": "fas fa-plus-circle"},
            ]
        },
        {
            "name": "Sales",
            "icon": "fas fa-cash-register",
            "submenus": [
                {"name": "New Sale", "url": "/sales/new/",
                    "icon": "fas fa-plus-circle"},
            ]
        },
        {
            "name": "Users",
            "icon": "fas fa-users-cog",
            "submenus": [
                {"name": "Change Password",
                    "url": "/settings/change-password/", "icon": "fas fa-key"},
            ]
        },
        {
            "name": "Reports",
            "icon": "fas fa-chart-bar",
            "submenus": [
                {"name": "Product Balance Report",
                    "url": "/reports/product-balance/", "icon": "fas fa-balance-scale"},
                {"name": "Sales Monitoring Report",
                    "url": "/reports/sales-monitoring/", "icon": "fas fa-file-alt"},
            ]
        },
        {
            "name": "Payment",
            "icon": "fas fa-money-check-alt",
            "submenus": [
                {"name": "Payment Process",
                    "url": "/payments/", "icon": "fas fa-credit-card"},
            ]
        },
        {
            "name": "SMS Manager",
            "icon": "fas fa-sms",
            "submenus": [
                {"name": "Bulk SMS Invoice", "url": "/bulk-sms-invoice/",
                    "icon": "fas fa-envelope-open-text"},
                {"name": "Send Customer Notice",
                    "url": "/send-customer-notice/", "icon": "fas fa-bullhorn"}
            ]
        }
    ]
    return {"menus": menus}
