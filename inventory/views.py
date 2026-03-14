from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q, Sum, Count, F
from django.http import JsonResponse
from django.core.paginator import Paginator
from decimal import Decimal

from .models import InventoryItem, Category, Supplier, StockAdjustment
from .forms import (
    InventoryItemForm, CategoryForm, SupplierForm,
    StockAdjustmentForm, InventorySearchForm
)


def dashboard(request):
    items = InventoryItem.objects.select_related('category', 'supplier')

    total_items = items.count()
    total_categories = Category.objects.count()
    total_suppliers = Supplier.objects.filter(is_active=True).count()

    low_stock_items = [item for item in items if item.is_low_stock and item.quantity > 0]
    out_of_stock_items = [item for item in items if item.quantity == 0]

    total_inventory_value = sum(item.total_value for item in items)

    items_by_category = (
        Category.objects.annotate(item_count=Count('items'))
        .filter(item_count__gt=0)
        .order_by('-item_count')[:6]
    )

    recent_adjustments = StockAdjustment.objects.select_related(
        'item', 'item__category'
    ).order_by('-created_at')[:10]

    context = {
        'total_items': total_items,
        'total_categories': total_categories,
        'total_suppliers': total_suppliers,
        'low_stock_count': len(low_stock_items),
        'out_of_stock_count': len(out_of_stock_items),
        'low_stock_items': low_stock_items[:5],
        'out_of_stock_items': out_of_stock_items[:5],
        'total_inventory_value': total_inventory_value,
        'items_by_category': items_by_category,
        'recent_adjustments': recent_adjustments,
    }
    return render(request, 'inventory/dashboard.html', context)


def inventory_list(request):
    form = InventorySearchForm(request.GET)
    items = InventoryItem.objects.select_related('category', 'supplier')

    search_query = request.GET.get('q', '').strip()
    category_filter = request.GET.get('category', '')
    stock_status_filter = request.GET.get('stock_status', '')
    sort_by = request.GET.get('sort', 'name')

    if search_query:
        items = items.filter(
            Q(name__icontains=search_query) |
            Q(category__name__icontains=search_query) |
            Q(supplier__name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    if category_filter:
        items = items.filter(category_id=category_filter)

    if stock_status_filter == 'low_stock':
        items = [item for item in items if item.is_low_stock and item.quantity > 0]
    elif stock_status_filter == 'out_of_stock':
        items = [item for item in items if item.quantity == 0]
    elif stock_status_filter == 'in_stock':
        items = [item for item in items if not item.is_low_stock]
    else:
        items = list(items)

    valid_sorts = ['name', '-name', 'quantity', '-quantity', 'unit_price', '-unit_price', '-last_updated']
    if sort_by not in valid_sorts:
        sort_by = 'name'

    if isinstance(items, list):
        reverse = sort_by.startswith('-')
        key = sort_by.lstrip('-')
        items = sorted(items, key=lambda x: getattr(x, key) or 0, reverse=reverse)
    else:
        items = items.order_by(sort_by)
        items = list(items)

    paginator = Paginator(items, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'form': form,
        'page_obj': page_obj,
        'items': page_obj,
        'total_count': len(items),
        'search_query': search_query,
        'categories': Category.objects.all(),
    }
    return render(request, 'inventory/inventory_list.html', context)


def item_detail(request, pk):
    item = get_object_or_404(InventoryItem.objects.select_related('category', 'supplier'), pk=pk)
    adjustments = StockAdjustment.objects.filter(item=item).order_by('-created_at')[:20]

    context = {
        'item': item,
        'adjustments': adjustments,
    }
    return render(request, 'inventory/item_detail.html', context)


def item_add(request):
    if request.method == 'POST':
        form = InventoryItemForm(request.POST)
        if form.is_valid():
            item = form.save()
            messages.success(request, f'"{item.name}" has been added to inventory.')
            return redirect('inventory:item_detail', pk=item.pk)
    else:
        form = InventoryItemForm()

    context = {
        'form': form,
        'title': 'Add Inventory Item',
        'submit_label': 'Add Item',
    }
    return render(request, 'inventory/item_form.html', context)


def item_edit(request, pk):
    item = get_object_or_404(InventoryItem, pk=pk)

    if request.method == 'POST':
        form = InventoryItemForm(request.POST, instance=item)
        if form.is_valid():
            item = form.save()
            messages.success(request, f'"{item.name}" has been updated.')
            return redirect('inventory:item_detail', pk=item.pk)
    else:
        form = InventoryItemForm(instance=item)

    context = {
        'form': form,
        'item': item,
        'title': f'Edit: {item.name}',
        'submit_label': 'Save Changes',
    }
    return render(request, 'inventory/item_form.html', context)


def item_delete(request, pk):
    item = get_object_or_404(InventoryItem, pk=pk)

    if request.method == 'POST':
        name = item.name
        item.delete()
        messages.success(request, f'"{name}" has been deleted.')
        return redirect('inventory:inventory_list')

    context = {'item': item}
    return render(request, 'inventory/item_confirm_delete.html', context)


def stock_adjustment(request, pk):
    item = get_object_or_404(InventoryItem, pk=pk)

    if request.method == 'POST':
        form = StockAdjustmentForm(item=item, data=request.POST)
        if form.is_valid():
            adjustment_type = form.cleaned_data['adjustment_type']
            quantity = form.cleaned_data['quantity']
            reason = form.cleaned_data.get('reason', '')

            previous_quantity = item.quantity

            if adjustment_type == 'add':
                item.quantity += quantity
            elif adjustment_type == 'remove':
                item.quantity -= quantity
            elif adjustment_type == 'set':
                item.quantity = quantity

            item.quantity = max(Decimal('0'), item.quantity)
            item.save()

            StockAdjustment.objects.create(
                item=item,
                adjustment_type=adjustment_type,
                quantity=quantity,
                previous_quantity=previous_quantity,
                new_quantity=item.quantity,
                reason=reason,
            )

            messages.success(
                request,
                f'Stock adjusted: {item.name} is now {item.quantity} {item.get_unit_display()}.'
            )
            return redirect('inventory:item_detail', pk=item.pk)
    else:
        form = StockAdjustmentForm(item=item)

    context = {
        'form': form,
        'item': item,
    }
    return render(request, 'inventory/stock_adjustment.html', context)


def category_list(request):
    categories = Category.objects.annotate(item_count=Count('items')).order_by('name')
    context = {'categories': categories}
    return render(request, 'inventory/category_list.html', context)


def category_add(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Category "{category.name}" has been created.')
            return redirect('inventory:category_list')
    else:
        form = CategoryForm()

    context = {'form': form, 'title': 'Add Category', 'submit_label': 'Add Category'}
    return render(request, 'inventory/category_form.html', context)


def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)

    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Category "{category.name}" updated.')
            return redirect('inventory:category_list')
    else:
        form = CategoryForm(instance=category)

    context = {'form': form, 'category': category, 'title': f'Edit: {category.name}', 'submit_label': 'Save'}
    return render(request, 'inventory/category_form.html', context)


def supplier_list(request):
    suppliers = Supplier.objects.annotate(item_count=Count('items')).order_by('name')
    context = {'suppliers': suppliers}
    return render(request, 'inventory/supplier_list.html', context)


def supplier_add(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            supplier = form.save()
            messages.success(request, f'Supplier "{supplier.name}" has been added.')
            return redirect('inventory:supplier_list')
    else:
        form = SupplierForm()

    context = {'form': form, 'title': 'Add Supplier', 'submit_label': 'Add Supplier'}
    return render(request, 'inventory/supplier_form.html', context)


def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)

    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            supplier = form.save()
            messages.success(request, f'Supplier "{supplier.name}" updated.')
            return redirect('inventory:supplier_list')
    else:
        form = SupplierForm(instance=supplier)

    context = {'form': form, 'supplier': supplier, 'title': f'Edit: {supplier.name}', 'submit_label': 'Save'}
    return render(request, 'inventory/supplier_form.html', context)


def reports(request):
    items = InventoryItem.objects.select_related('category', 'supplier')

    category_stats = []
    for category in Category.objects.annotate(item_count=Count('items')).filter(item_count__gt=0):
        cat_items = items.filter(category=category)
        total_value = sum(item.total_value for item in cat_items)
        low_stock_count = sum(1 for item in cat_items if item.is_low_stock)
        category_stats.append({
            'category': category,
            'item_count': category.item_count,
            'total_value': total_value,
            'low_stock_count': low_stock_count,
        })

    category_stats.sort(key=lambda x: x['total_value'], reverse=True)

    total_value = sum(item.total_value for item in items)
    low_stock_items = [item for item in items if item.is_low_stock]
    out_of_stock_items = [item for item in items if item.quantity == 0]

    top_value_items = sorted(items, key=lambda x: x.total_value, reverse=True)[:10]

    context = {
        'category_stats': category_stats,
        'total_value': total_value,
        'low_stock_count': len(low_stock_items),
        'out_of_stock_count': len(out_of_stock_items),
        'top_value_items': top_value_items,
        'total_items': items.count(),
    }
    return render(request, 'inventory/reports.html', context)
