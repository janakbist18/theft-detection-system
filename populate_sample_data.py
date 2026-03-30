#!/usr/bin/env python
"""
populate_sample_data.py
Script to populate the database with sample products for testing
Run with: python manage.py shell < populate_sample_data.py
Or: python manage.py shell then: exec(open('populate_sample_data.py').read())
"""

from store.models import Product
from decimal import Decimal

# Sample products for a retail store
SAMPLE_PRODUCTS = [
    {
        "name": "Laptop Computer",
        "barcode": "1001001001001",
        "price": Decimal("45000.00"),
        "stock": 12,
        "description": "High-performance laptop with 16GB RAM"
    },
    {
        "name": "Wireless Mouse",
        "barcode": "1002002002002",
        "price": Decimal("1500.00"),
        "stock": 45,
        "description": "Ergonomic wireless mouse with 2.4GHz receiver"
    },
    {
        "name": "USB-C Cable",
        "barcode": "1003003003003",
        "price": Decimal("500.00"),
        "stock": 120,
        "description": "High-speed USB-C to USB-C charging cable"
    },
    {
        "name": "Phone Screen Protector",
        "barcode": "1004004004004",
        "price": Decimal("300.00"),
        "stock": 85,
        "description": "Tempered glass screen protector for smartphones"
    },
    {
        "name": "Wireless Charger",
        "barcode": "1005005005005",
        "price": Decimal("2000.00"),
        "stock": 28,
        "description": "Fast wireless charging pad for phones"
    },
    {
        "name": "HDMI Cable",
        "barcode": "1006006006006",
        "price": Decimal("600.00"),
        "stock": 60,
        "description": "4K HDMI 2.1 cable 3 meter"
    },
    {
        "name": "Bluetooth Speaker",
        "barcode": "1007007007007",
        "price": Decimal("3500.00"),
        "stock": 35,
        "description": "Portable waterproof Bluetooth speaker"
    },
    {
        "name": "Phone Case",
        "barcode": "1008008008008",
        "price": Decimal("800.00"),
        "stock": 150,
        "description": "Shockproof silicone phone case"
    },
    {
        "name": "Laptop Cooling Pad",
        "barcode": "1009009009009",
        "price": Decimal("2500.00"),
        "stock": 22,
        "description": "5-fan laptop cooling pad with USB power"
    },
    {
        "name": "External Hard Drive",
        "barcode": "1010010010010",
        "price": Decimal("5500.00"),
        "stock": 18,
        "description": "1TB portable external hard drive"
    },
    {
        "name": "USB Hub",
        "barcode": "1011011011011",
        "price": Decimal("1200.00"),
        "stock": 40,
        "description": "7-port USB 3.0 hub with power adapter"
    },
    {
        "name": "Keyboard",
        "barcode": "1012012012012",
        "price": Decimal("3000.00"),
        "stock": 25,
        "description": "Mechanical gaming keyboard with RGB"
    },
    {
        "name": "Monitor Stand",
        "barcode": "1013013013013",
        "price": Decimal("1800.00"),
        "stock": 15,
        "description": "Adjustable monitor riser with storage"
    },
    {
        "name": "Web Camera",
        "barcode": "1014014014014",
        "price": Decimal("2200.00"),
        "stock": 20,
        "description": "1080p HD webcam with mic"
    },
    {
        "name": "Power Bank",
        "barcode": "1015015015015",
        "price": Decimal("2800.00"),
        "stock": 50,
        "description": "20000mAh power bank with fast charging"
    }
]

def populate_database():
    """Create sample products in database"""
    print("=" * 60)
    print("POPULATING DATABASE WITH SAMPLE PRODUCTS")
    print("=" * 60)

    created_count = 0
    skipped_count = 0

    for product_data in SAMPLE_PRODUCTS:
        barcode = product_data['barcode']

        # Check if product already exists
        if Product.objects.filter(barcode=barcode).exists():
            print(f"⊘ SKIPPED: {product_data['name']} (already exists)")
            skipped_count += 1
            continue

        # Create product
        product = Product.objects.create(**product_data)
        print(f"✓ CREATED: {product.name} | Barcode: {barcode} | Stock: {product.stock}")
        created_count += 1

    print("\n" + "=" * 60)
    print(f"SUMMARY: {created_count} products created, {skipped_count} skipped")
    print("=" * 60)
    print("\nSample products are now available in the system!")
    print("\nYou can:")
    print("1. Test billing by entering barcodes: 1001001001001, 1002002002002, etc.")
    print("2. View products at: http://127.0.0.1:8000/products/")
    print("3. Add more products in Django admin: http://127.0.0.1:8000/admin/")
    print("=" * 60)

if __name__ == "__main__":
    populate_database()
