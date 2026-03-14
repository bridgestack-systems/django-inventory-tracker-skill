from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Supplier, InventoryItem, StockAdjustment


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'item_count', 'description_short', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['name']

    def item_count(self, obj):
        count = obj.inventoryitem_set.count()
        return format_html('<strong>{}</strong>', count)
    item_count.short_description = 'Items'

    def description_short(self, obj):
        return (obj.description[:60] + '…') if len(obj.description) > 60 else obj.description or '—'
    description_short.short_description = 'Description'


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'contact_person', 'email', 'phone', 'is_active', 'item_count']
    list_filter = ['is_active']
    search_fields = ['name', 'contact_person', 'email']
    ordering = ['name']
    list_editable = ['is_active']

    def item_count(self, obj):
        return obj.items.count()
    item_count.short_description = 'Items Supplied'


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'category', 'supplier', 'quantity_display',
        'unit', 'unit_price', 'total_value_display', 'stock_status_badge', 'last_updated'
    ]
    list_filter = ['category', 'supplier', 'unit']
    search_fields = ['name', 'description', 'category__name', 'supplier__name']
    ordering = ['name']
    readonly_fields = ['last_updated', 'created_at']
    list_per_page = 30

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'category', 'supplier', 'description')
        }),
        ('Stock Details', {
            'fields': ('quantity', 'unit', 'reorder_level')
        }),
        ('Pricing', {
            'fields': ('unit_price',)
        }),
        ('Timestamps', {
            'fields': ('last_updated', 'created_at'),
            'classes': ('collapse',)
        }),
    )

    def quantity_display(self, obj):
        color = 'red' if obj.quantity == 0 else 'orange' if obj.is_low_stock else 'green'
        return format_html(
            '<span style="color:{}; font-weight:bold">{}</span>',
            color, obj.quantity
        )
    quantity_display.short_description = 'Quantity'

    def total_value_display(self, obj):
        return format_html('${:.2f}', obj.total_value)
    total_value_display.short_description = 'Total Value'

    def stock_status_badge(self, obj):
        if obj.quantity == 0:
            return format_html(
                '<span style="background:#dc3545;color:white;padding:2px 8px;border-radius:4px;font-size:0.8em">Out of Stock</span>'
            )
        if obj.is_low_stock:
            return format_html(
                '<span style="background:#ffc107;color:#000;padding:2px 8px;border-radius:4px;font-size:0.8em">Low Stock</span>'
            )
        return format_html(
            '<span style="background:#198754;color:white;padding:2px 8px;border-radius:4px;font-size:0.8em">In Stock</span>'
        )
    stock_status_badge.short_description = 'Status'


@admin.register(StockAdjustment)
class StockAdjustmentAdmin(admin.ModelAdmin):
    list_display = [
        'item', 'adjustment_type', 'quantity', 'previous_quantity',
        'new_quantity', 'reason_short', 'created_at'
    ]
    list_filter = ['adjustment_type', 'item__category', 'created_at']
    search_fields = ['item__name', 'reason']
    ordering = ['-created_at']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'

    def reason_short(self, obj):
        if not obj.reason:
            return '—'
        return (obj.reason[:50] + '…') if len(obj.reason) > 50 else obj.reason
    reason_short.short_description = 'Reason'

    def has_add_permission(self, request):
        return False


# Customize admin site headers
admin.site.site_header = 'RestaurantIQ Admin'
admin.site.site_title = 'RestaurantIQ'
admin.site.index_title = 'Inventory Management'
