from django.urls import path
from . import views

app_name = 'inventory'

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),

    # Inventory Items
    path('inventory/', views.inventory_list, name='inventory_list'),
    path('inventory/add/', views.item_add, name='item_add'),
    path('inventory/<int:pk>/', views.item_detail, name='item_detail'),
    path('inventory/<int:pk>/edit/', views.item_edit, name='item_edit'),
    path('inventory/<int:pk>/delete/', views.item_delete, name='item_delete'),
    path('inventory/<int:pk>/adjust/', views.stock_adjustment, name='stock_adjustment'),

    # Categories
    path('categories/', views.category_list, name='category_list'),
    path('categories/add/', views.category_add, name='category_add'),
    path('categories/<int:pk>/edit/', views.category_edit, name='category_edit'),

    # Suppliers
    path('suppliers/', views.supplier_list, name='supplier_list'),
    path('suppliers/add/', views.supplier_add, name='supplier_add'),
    path('suppliers/<int:pk>/edit/', views.supplier_edit, name='supplier_edit'),

    # Reports
    path('reports/', views.reports, name='reports'),
]
