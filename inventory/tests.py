from django.test import TestCase, Client
from django.urls import reverse
from decimal import Decimal
from .models import Category, Supplier, InventoryItem, StockAdjustment


class CategoryModelTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name='Vegetables',
            description='Fresh vegetables'
        )

    def test_str(self):
        self.assertEqual(str(self.category), 'Vegetables')

    def test_item_count_empty(self):
        self.assertEqual(self.category.item_count(), 0)


class SupplierModelTest(TestCase):
    def setUp(self):
        self.supplier = Supplier.objects.create(
            name='Test Supplier',
            email='test@supplier.com'
        )

    def test_str(self):
        self.assertEqual(str(self.supplier), 'Test Supplier')

    def test_default_active(self):
        self.assertTrue(self.supplier.is_active)


class InventoryItemModelTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Produce')
        self.supplier = Supplier.objects.create(name='Farm Co.')
        self.item = InventoryItem.objects.create(
            name='Tomatoes',
            category=self.category,
            supplier=self.supplier,
            quantity=Decimal('10.00'),
            unit='kg',
            unit_price=Decimal('2.50'),
            reorder_level=Decimal('5.00'),
        )

    def test_str(self):
        self.assertIn('Tomatoes', str(self.item))

    def test_total_value(self):
        self.assertEqual(self.item.total_value, Decimal('25.00'))

    def test_is_low_stock_false(self):
        self.assertFalse(self.item.is_low_stock)

    def test_is_low_stock_true(self):
        self.item.quantity = Decimal('3.00')
        self.item.save()
        self.assertTrue(self.item.is_low_stock)

    def test_is_low_stock_at_reorder_level(self):
        self.item.quantity = Decimal('5.00')
        self.item.save()
        self.assertTrue(self.item.is_low_stock)

    def test_stock_status_in_stock(self):
        self.assertEqual(self.item.stock_status, 'in_stock')

    def test_stock_status_low_stock(self):
        self.item.quantity = Decimal('3.00')
        self.item.save()
        self.assertEqual(self.item.stock_status, 'low_stock')

    def test_stock_status_out_of_stock(self):
        self.item.quantity = Decimal('0.00')
        self.item.save()
        self.assertEqual(self.item.stock_status, 'out_of_stock')

    def test_category_item_count(self):
        self.assertEqual(self.category.item_count(), 1)


class StockAdjustmentModelTest(TestCase):
    def setUp(self):
        category = Category.objects.create(name='Produce')
        self.item = InventoryItem.objects.create(
            name='Carrots',
            category=category,
            quantity=Decimal('20.00'),
            unit='kg',
            unit_price=Decimal('1.50'),
            reorder_level=Decimal('5.00'),
        )

    def test_str(self):
        adj = StockAdjustment.objects.create(
            item=self.item,
            adjustment_type='add',
            quantity=Decimal('5.00'),
            previous_quantity=Decimal('20.00'),
            new_quantity=Decimal('25.00'),
        )
        self.assertIn('Carrots', str(adj))


class DashboardViewTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_dashboard_loads(self):
        response = self.client.get(reverse('inventory:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'inventory/dashboard.html')

    def test_dashboard_context_keys(self):
        response = self.client.get(reverse('inventory:dashboard'))
        self.assertIn('total_items', response.context)
        self.assertIn('low_stock_count', response.context)
        self.assertIn('out_of_stock_count', response.context)
        self.assertIn('total_inventory_value', response.context)


class InventoryListViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name='Dairy')
        self.item = InventoryItem.objects.create(
            name='Whole Milk',
            category=self.category,
            quantity=Decimal('50.00'),
            unit='L',
            unit_price=Decimal('1.20'),
            reorder_level=Decimal('10.00'),
        )

    def test_list_loads(self):
        response = self.client.get(reverse('inventory:inventory_list'))
        self.assertEqual(response.status_code, 200)

    def test_search_returns_results(self):
        response = self.client.get(reverse('inventory:inventory_list'), {'q': 'Milk'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Whole Milk')

    def test_search_no_results(self):
        response = self.client.get(reverse('inventory:inventory_list'), {'q': 'xyz_nonexistent'})
        self.assertNotContains(response, 'Whole Milk')

    def test_category_filter(self):
        response = self.client.get(
            reverse('inventory:inventory_list'), {'category': self.category.pk}
        )
        self.assertContains(response, 'Whole Milk')


class ItemDetailViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        category = Category.objects.create(name='Meats')
        self.item = InventoryItem.objects.create(
            name='Chicken Breast',
            category=category,
            quantity=Decimal('20.00'),
            unit='kg',
            unit_price=Decimal('8.50'),
            reorder_level=Decimal('5.00'),
        )

    def test_detail_loads(self):
        response = self.client.get(reverse('inventory:item_detail', kwargs={'pk': self.item.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Chicken Breast')

    def test_detail_404(self):
        response = self.client.get(reverse('inventory:item_detail', kwargs={'pk': 99999}))
        self.assertEqual(response.status_code, 404)


class ItemAddViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name='Spices')

    def test_add_form_loads(self):
        response = self.client.get(reverse('inventory:item_add'))
        self.assertEqual(response.status_code, 200)

    def test_add_item_post(self):
        data = {
            'name': 'Black Pepper',
            'category': self.category.pk,
            'quantity': '2.00',
            'unit': 'kg',
            'unit_price': '18.00',
            'reorder_level': '0.50',
            'description': '',
        }
        response = self.client.post(reverse('inventory:item_add'), data)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(InventoryItem.objects.filter(name='Black Pepper').exists())

    def test_add_item_invalid(self):
        response = self.client.post(reverse('inventory:item_add'), {'name': ''})
        self.assertEqual(response.status_code, 200)


class StockAdjustmentViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        category = Category.objects.create(name='Produce')
        self.item = InventoryItem.objects.create(
            name='Onions',
            category=category,
            quantity=Decimal('20.00'),
            unit='kg',
            unit_price=Decimal('1.20'),
            reorder_level=Decimal('5.00'),
        )

    def test_adjustment_form_loads(self):
        response = self.client.get(reverse('inventory:stock_adjustment', kwargs={'pk': self.item.pk}))
        self.assertEqual(response.status_code, 200)

    def test_add_stock(self):
        response = self.client.post(
            reverse('inventory:stock_adjustment', kwargs={'pk': self.item.pk}),
            {'adjustment_type': 'add', 'quantity': '10.00', 'reason': 'Delivery'}
        )
        self.assertEqual(response.status_code, 302)
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, Decimal('30.00'))

    def test_remove_stock(self):
        response = self.client.post(
            reverse('inventory:stock_adjustment', kwargs={'pk': self.item.pk}),
            {'adjustment_type': 'remove', 'quantity': '5.00', 'reason': 'Used in kitchen'}
        )
        self.assertEqual(response.status_code, 302)
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, Decimal('15.00'))

    def test_set_stock(self):
        response = self.client.post(
            reverse('inventory:stock_adjustment', kwargs={'pk': self.item.pk}),
            {'adjustment_type': 'set', 'quantity': '100.00', 'reason': 'Inventory count'}
        )
        self.assertEqual(response.status_code, 302)
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, Decimal('100.00'))

    def test_remove_more_than_available(self):
        response = self.client.post(
            reverse('inventory:stock_adjustment', kwargs={'pk': self.item.pk}),
            {'adjustment_type': 'remove', 'quantity': '999.00', 'reason': ''}
        )
        self.assertEqual(response.status_code, 200)  # form re-shown with error
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, Decimal('20.00'))  # unchanged

    def test_adjustment_record_created(self):
        self.client.post(
            reverse('inventory:stock_adjustment', kwargs={'pk': self.item.pk}),
            {'adjustment_type': 'add', 'quantity': '5.00', 'reason': 'Test'}
        )
        self.assertEqual(StockAdjustment.objects.filter(item=self.item).count(), 1)

    def test_adjustment_record_stores_correct_values(self):
        self.client.post(
            reverse('inventory:stock_adjustment', kwargs={'pk': self.item.pk}),
            {'adjustment_type': 'add', 'quantity': '5.00', 'reason': 'Test'}
        )
        adj = StockAdjustment.objects.get(item=self.item)
        self.assertEqual(adj.previous_quantity, Decimal('20.00'))
        self.assertEqual(adj.new_quantity, Decimal('25.00'))
        self.assertEqual(adj.quantity, Decimal('5.00'))
