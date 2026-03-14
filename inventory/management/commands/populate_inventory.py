"""
Management command to populate the database with sample restaurant inventory data.

Usage: python manage.py populate_inventory
       python manage.py populate_inventory --clear  (clears existing data first)
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from decimal import Decimal
from inventory.models import Category, Supplier, InventoryItem, StockAdjustment


CATEGORIES = [
    {'name': 'Vegetables & Produce', 'description': 'Fresh vegetables, fruits, and herbs'},
    {'name': 'Meat & Poultry', 'description': 'Beef, chicken, pork, and other meats'},
    {'name': 'Seafood', 'description': 'Fresh and frozen fish and shellfish'},
    {'name': 'Dairy & Eggs', 'description': 'Milk, cheese, butter, eggs, and cream'},
    {'name': 'Dry Goods & Grains', 'description': 'Flour, rice, pasta, cereals, and grains'},
    {'name': 'Oils & Condiments', 'description': 'Cooking oils, sauces, and condiments'},
    {'name': 'Spices & Herbs', 'description': 'Dried spices, herbs, and seasonings'},
    {'name': 'Beverages', 'description': 'Juices, sodas, water, and other drinks'},
    {'name': 'Frozen Foods', 'description': 'Frozen items requiring cold storage'},
    {'name': 'Packaging & Supplies', 'description': 'Take-out containers, napkins, and service supplies'},
]

SUPPLIERS = [
    {
        'name': 'Fresh Farm Produce Co.',
        'contact_person': 'Maria Garcia',
        'email': 'orders@freshfarm.com',
        'phone': '555-0101',
        'address': '123 Farm Road, Countryside, CA 90001',
        'is_active': True,
    },
    {
        'name': 'Premium Meats & Poultry',
        'contact_person': 'James Wilson',
        'email': 'sales@premiummeats.com',
        'phone': '555-0102',
        'address': '456 Butcher Lane, Meatville, TX 75001',
        'is_active': True,
    },
    {
        'name': 'Ocean Fresh Seafood',
        'contact_person': 'Sarah Chen',
        'email': 'info@oceanfresh.com',
        'phone': '555-0103',
        'address': '789 Harbor Drive, Portside, ME 04001',
        'is_active': True,
    },
    {
        'name': 'Golden Valley Dairy',
        'contact_person': 'Robert Kim',
        'email': 'orders@goldenvalley.com',
        'phone': '555-0104',
        'address': '321 Dairy Way, Milktown, WI 53001',
        'is_active': True,
    },
    {
        'name': 'Continental Dry Goods',
        'contact_person': 'Lisa Patel',
        'email': 'supply@continental.com',
        'phone': '555-0105',
        'address': '654 Warehouse Blvd, Commerce City, IL 60001',
        'is_active': True,
    },
    {
        'name': 'Spice World Inc.',
        'contact_person': 'Ahmed Hassan',
        'email': 'orders@spiceworld.com',
        'phone': '555-0106',
        'address': '987 Spice Market, Flavortown, NY 10001',
        'is_active': True,
    },
]

INVENTORY_ITEMS = [
    # Vegetables & Produce
    {'name': 'Roma Tomatoes', 'category': 'Vegetables & Produce', 'supplier': 'Fresh Farm Produce Co.', 'quantity': '25', 'unit': 'kg', 'unit_price': '2.50', 'reorder_level': '5'},
    {'name': 'Yellow Onions', 'category': 'Vegetables & Produce', 'supplier': 'Fresh Farm Produce Co.', 'quantity': '30', 'unit': 'kg', 'unit_price': '1.20', 'reorder_level': '8'},
    {'name': 'Garlic Bulbs', 'category': 'Vegetables & Produce', 'supplier': 'Fresh Farm Produce Co.', 'quantity': '8', 'unit': 'kg', 'unit_price': '4.50', 'reorder_level': '3'},
    {'name': 'Bell Peppers (Mixed)', 'category': 'Vegetables & Produce', 'supplier': 'Fresh Farm Produce Co.', 'quantity': '15', 'unit': 'kg', 'unit_price': '3.80', 'reorder_level': '4'},
    {'name': 'Fresh Spinach', 'category': 'Vegetables & Produce', 'supplier': 'Fresh Farm Produce Co.', 'quantity': '2', 'unit': 'kg', 'unit_price': '5.20', 'reorder_level': '3', 'description': 'Baby spinach leaves'},
    {'name': 'Broccoli', 'category': 'Vegetables & Produce', 'supplier': 'Fresh Farm Produce Co.', 'quantity': '12', 'unit': 'kg', 'unit_price': '2.90', 'reorder_level': '4'},
    {'name': 'Carrots', 'category': 'Vegetables & Produce', 'supplier': 'Fresh Farm Produce Co.', 'quantity': '20', 'unit': 'kg', 'unit_price': '1.40', 'reorder_level': '5'},
    {'name': 'Fresh Basil', 'category': 'Vegetables & Produce', 'supplier': 'Fresh Farm Produce Co.', 'quantity': '1.5', 'unit': 'kg', 'unit_price': '18.00', 'reorder_level': '0.5'},
    {'name': 'Lemons', 'category': 'Vegetables & Produce', 'supplier': 'Fresh Farm Produce Co.', 'quantity': '10', 'unit': 'kg', 'unit_price': '2.00', 'reorder_level': '3'},
    {'name': 'Mushrooms (Button)', 'category': 'Vegetables & Produce', 'supplier': 'Fresh Farm Produce Co.', 'quantity': '0', 'unit': 'kg', 'unit_price': '6.50', 'reorder_level': '3'},

    # Meat & Poultry
    {'name': 'Chicken Breast (Boneless)', 'category': 'Meat & Poultry', 'supplier': 'Premium Meats & Poultry', 'quantity': '40', 'unit': 'kg', 'unit_price': '8.50', 'reorder_level': '10'},
    {'name': 'Ground Beef (80/20)', 'category': 'Meat & Poultry', 'supplier': 'Premium Meats & Poultry', 'quantity': '25', 'unit': 'kg', 'unit_price': '9.20', 'reorder_level': '8'},
    {'name': 'Beef Tenderloin', 'category': 'Meat & Poultry', 'supplier': 'Premium Meats & Poultry', 'quantity': '8', 'unit': 'kg', 'unit_price': '32.00', 'reorder_level': '3'},
    {'name': 'Pork Ribs', 'category': 'Meat & Poultry', 'supplier': 'Premium Meats & Poultry', 'quantity': '15', 'unit': 'kg', 'unit_price': '11.50', 'reorder_level': '5'},
    {'name': 'Lamb Chops', 'category': 'Meat & Poultry', 'supplier': 'Premium Meats & Poultry', 'quantity': '4', 'unit': 'kg', 'unit_price': '28.00', 'reorder_level': '3', 'description': 'Premium New Zealand lamb'},
    {'name': 'Chicken Thighs', 'category': 'Meat & Poultry', 'supplier': 'Premium Meats & Poultry', 'quantity': '30', 'unit': 'kg', 'unit_price': '6.80', 'reorder_level': '8'},
    {'name': 'Italian Sausages', 'category': 'Meat & Poultry', 'supplier': 'Premium Meats & Poultry', 'quantity': '12', 'unit': 'kg', 'unit_price': '12.00', 'reorder_level': '4'},

    # Seafood
    {'name': 'Atlantic Salmon Fillet', 'category': 'Seafood', 'supplier': 'Ocean Fresh Seafood', 'quantity': '10', 'unit': 'kg', 'unit_price': '22.00', 'reorder_level': '4'},
    {'name': 'Tiger Shrimp (16-20)', 'category': 'Seafood', 'supplier': 'Ocean Fresh Seafood', 'quantity': '6', 'unit': 'kg', 'unit_price': '28.50', 'reorder_level': '3'},
    {'name': 'Sea Bass Fillet', 'category': 'Seafood', 'supplier': 'Ocean Fresh Seafood', 'quantity': '5', 'unit': 'kg', 'unit_price': '35.00', 'reorder_level': '2'},
    {'name': 'Calamari (Whole)', 'category': 'Seafood', 'supplier': 'Ocean Fresh Seafood', 'quantity': '0', 'unit': 'kg', 'unit_price': '15.00', 'reorder_level': '3'},
    {'name': 'Tuna Steak', 'category': 'Seafood', 'supplier': 'Ocean Fresh Seafood', 'quantity': '4', 'unit': 'kg', 'unit_price': '40.00', 'reorder_level': '2'},

    # Dairy & Eggs
    {'name': 'Whole Milk', 'category': 'Dairy & Eggs', 'supplier': 'Golden Valley Dairy', 'quantity': '50', 'unit': 'L', 'unit_price': '1.20', 'reorder_level': '15'},
    {'name': 'Heavy Cream', 'category': 'Dairy & Eggs', 'supplier': 'Golden Valley Dairy', 'quantity': '20', 'unit': 'L', 'unit_price': '3.50', 'reorder_level': '8'},
    {'name': 'Unsalted Butter', 'category': 'Dairy & Eggs', 'supplier': 'Golden Valley Dairy', 'quantity': '15', 'unit': 'kg', 'unit_price': '8.00', 'reorder_level': '5'},
    {'name': 'Parmesan Cheese', 'category': 'Dairy & Eggs', 'supplier': 'Golden Valley Dairy', 'quantity': '5', 'unit': 'kg', 'unit_price': '24.00', 'reorder_level': '2'},
    {'name': 'Mozzarella Cheese', 'category': 'Dairy & Eggs', 'supplier': 'Golden Valley Dairy', 'quantity': '8', 'unit': 'kg', 'unit_price': '14.00', 'reorder_level': '3'},
    {'name': 'Large Eggs', 'category': 'Dairy & Eggs', 'supplier': 'Golden Valley Dairy', 'quantity': '30', 'unit': 'dozen', 'unit_price': '4.50', 'reorder_level': '10'},
    {'name': 'Greek Yogurt', 'category': 'Dairy & Eggs', 'supplier': 'Golden Valley Dairy', 'quantity': '10', 'unit': 'kg', 'unit_price': '5.50', 'reorder_level': '3'},

    # Dry Goods & Grains
    {'name': 'All-Purpose Flour', 'category': 'Dry Goods & Grains', 'supplier': 'Continental Dry Goods', 'quantity': '50', 'unit': 'kg', 'unit_price': '0.90', 'reorder_level': '15'},
    {'name': 'Basmati Rice', 'category': 'Dry Goods & Grains', 'supplier': 'Continental Dry Goods', 'quantity': '40', 'unit': 'kg', 'unit_price': '2.20', 'reorder_level': '10'},
    {'name': 'Penne Pasta', 'category': 'Dry Goods & Grains', 'supplier': 'Continental Dry Goods', 'quantity': '25', 'unit': 'kg', 'unit_price': '2.00', 'reorder_level': '8'},
    {'name': 'Spaghetti', 'category': 'Dry Goods & Grains', 'supplier': 'Continental Dry Goods', 'quantity': '20', 'unit': 'kg', 'unit_price': '1.80', 'reorder_level': '6'},
    {'name': 'Arborio Rice', 'category': 'Dry Goods & Grains', 'supplier': 'Continental Dry Goods', 'quantity': '8', 'unit': 'kg', 'unit_price': '4.50', 'reorder_level': '3'},
    {'name': 'Panko Breadcrumbs', 'category': 'Dry Goods & Grains', 'supplier': 'Continental Dry Goods', 'quantity': '10', 'unit': 'kg', 'unit_price': '3.20', 'reorder_level': '3'},
    {'name': 'Granulated Sugar', 'category': 'Dry Goods & Grains', 'supplier': 'Continental Dry Goods', 'quantity': '20', 'unit': 'kg', 'unit_price': '0.85', 'reorder_level': '5'},

    # Oils & Condiments
    {'name': 'Extra Virgin Olive Oil', 'category': 'Oils & Condiments', 'supplier': 'Continental Dry Goods', 'quantity': '20', 'unit': 'L', 'unit_price': '9.50', 'reorder_level': '5'},
    {'name': 'Vegetable Oil', 'category': 'Oils & Condiments', 'supplier': 'Continental Dry Goods', 'quantity': '30', 'unit': 'L', 'unit_price': '2.80', 'reorder_level': '10'},
    {'name': 'Soy Sauce', 'category': 'Oils & Condiments', 'supplier': 'Continental Dry Goods', 'quantity': '15', 'unit': 'L', 'unit_price': '4.20', 'reorder_level': '4'},
    {'name': 'Balsamic Vinegar', 'category': 'Oils & Condiments', 'supplier': 'Continental Dry Goods', 'quantity': '8', 'unit': 'L', 'unit_price': '12.00', 'reorder_level': '2'},
    {'name': 'Worcestershire Sauce', 'category': 'Oils & Condiments', 'supplier': 'Continental Dry Goods', 'quantity': '6', 'unit': 'bottle', 'unit_price': '5.50', 'reorder_level': '2'},
    {'name': 'Tomato Paste', 'category': 'Oils & Condiments', 'supplier': 'Continental Dry Goods', 'quantity': '24', 'unit': 'can', 'unit_price': '1.80', 'reorder_level': '8'},

    # Spices & Herbs
    {'name': 'Sea Salt (Coarse)', 'category': 'Spices & Herbs', 'supplier': 'Spice World Inc.', 'quantity': '10', 'unit': 'kg', 'unit_price': '2.50', 'reorder_level': '3'},
    {'name': 'Black Pepper (Ground)', 'category': 'Spices & Herbs', 'supplier': 'Spice World Inc.', 'quantity': '3', 'unit': 'kg', 'unit_price': '18.00', 'reorder_level': '1'},
    {'name': 'Paprika (Smoked)', 'category': 'Spices & Herbs', 'supplier': 'Spice World Inc.', 'quantity': '2', 'unit': 'kg', 'unit_price': '22.00', 'reorder_level': '0.5'},
    {'name': 'Cumin (Ground)', 'category': 'Spices & Herbs', 'supplier': 'Spice World Inc.', 'quantity': '1.5', 'unit': 'kg', 'unit_price': '15.00', 'reorder_level': '0.5'},
    {'name': 'Dried Oregano', 'category': 'Spices & Herbs', 'supplier': 'Spice World Inc.', 'quantity': '1', 'unit': 'kg', 'unit_price': '20.00', 'reorder_level': '0.3'},
    {'name': 'Cinnamon (Ground)', 'category': 'Spices & Herbs', 'supplier': 'Spice World Inc.', 'quantity': '0.8', 'unit': 'kg', 'unit_price': '25.00', 'reorder_level': '0.3'},
    {'name': 'Cayenne Pepper', 'category': 'Spices & Herbs', 'supplier': 'Spice World Inc.', 'quantity': '0.5', 'unit': 'kg', 'unit_price': '28.00', 'reorder_level': '0.2'},
    {'name': 'Turmeric (Ground)', 'category': 'Spices & Herbs', 'supplier': 'Spice World Inc.', 'quantity': '0', 'unit': 'kg', 'unit_price': '20.00', 'reorder_level': '0.3'},

    # Beverages
    {'name': 'Sparkling Water (1L)', 'category': 'Beverages', 'supplier': None, 'quantity': '120', 'unit': 'bottle', 'unit_price': '1.20', 'reorder_level': '48'},
    {'name': 'Orange Juice (1L)', 'category': 'Beverages', 'supplier': None, 'quantity': '24', 'unit': 'bottle', 'unit_price': '3.50', 'reorder_level': '12'},
    {'name': 'Club Soda (Can)', 'category': 'Beverages', 'supplier': None, 'quantity': '5', 'unit': 'box', 'unit_price': '12.00', 'reorder_level': '3'},

    # Packaging & Supplies
    {'name': 'Take-Out Containers (32oz)', 'category': 'Packaging & Supplies', 'supplier': None, 'quantity': '500', 'unit': 'unit', 'unit_price': '0.25', 'reorder_level': '100'},
    {'name': 'Napkins (White)', 'category': 'Packaging & Supplies', 'supplier': None, 'quantity': '10', 'unit': 'bag', 'unit_price': '8.50', 'reorder_level': '3'},
    {'name': 'Aluminum Foil (500m roll)', 'category': 'Packaging & Supplies', 'supplier': None, 'quantity': '4', 'unit': 'unit', 'unit_price': '22.00', 'reorder_level': '2'},
    {'name': 'Food Gloves (Box of 100)', 'category': 'Packaging & Supplies', 'supplier': None, 'quantity': '8', 'unit': 'box', 'unit_price': '15.00', 'reorder_level': '3'},
]


class Command(BaseCommand):
    help = 'Populate the database with sample restaurant inventory data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear all existing inventory data before populating',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('Clearing existing data...')
            StockAdjustment.objects.all().delete()
            InventoryItem.objects.all().delete()
            Supplier.objects.all().delete()
            Category.objects.all().delete()
            self.stdout.write(self.style.WARNING('All existing data cleared.'))

        # Create categories
        self.stdout.write('Creating categories...')
        category_map = {}
        for cat_data in CATEGORIES:
            cat, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={'description': cat_data['description']}
            )
            category_map[cat.name] = cat
            if created:
                self.stdout.write(f'  + Category: {cat.name}')

        # Create suppliers
        self.stdout.write('Creating suppliers...')
        supplier_map = {}
        for sup_data in SUPPLIERS:
            sup, created = Supplier.objects.get_or_create(
                name=sup_data['name'],
                defaults={
                    'contact_person': sup_data['contact_person'],
                    'email': sup_data['email'],
                    'phone': sup_data['phone'],
                    'address': sup_data['address'],
                    'is_active': sup_data['is_active'],
                }
            )
            supplier_map[sup.name] = sup
            if created:
                self.stdout.write(f'  + Supplier: {sup.name}')

        # Create inventory items
        self.stdout.write('Creating inventory items...')
        created_count = 0
        for item_data in INVENTORY_ITEMS:
            supplier = supplier_map.get(item_data['supplier']) if item_data.get('supplier') else None
            category = category_map.get(item_data['category'])

            if not category:
                self.stdout.write(self.style.WARNING(f'  ! Category not found: {item_data["category"]}'))
                continue

            item, created = InventoryItem.objects.get_or_create(
                name=item_data['name'],
                defaults={
                    'category': category,
                    'supplier': supplier,
                    'quantity': Decimal(item_data['quantity']),
                    'unit': item_data['unit'],
                    'unit_price': Decimal(item_data['unit_price']),
                    'reorder_level': Decimal(item_data['reorder_level']),
                    'description': item_data.get('description', ''),
                }
            )
            if created:
                created_count += 1

        # Create a superuser if none exists
        from django.contrib.auth.models import User
        if not User.objects.filter(is_superuser=True).exists():
            User.objects.create_superuser('admin', 'admin@restaurant.com', 'admin123')
            self.stdout.write(self.style.SUCCESS('\nAdmin user created: admin / admin123'))

        self.stdout.write('\n' + self.style.SUCCESS(
            f'Successfully populated:\n'
            f'  - {len(CATEGORIES)} categories\n'
            f'  - {len(SUPPLIERS)} suppliers\n'
            f'  - {created_count} inventory items\n'
        ))

        # Summary of low stock items
        low_stock = [i for i in InventoryItem.objects.all() if i.is_low_stock]
        if low_stock:
            self.stdout.write(self.style.WARNING(
                f'  - {len(low_stock)} items are at or below reorder level'
            ))
