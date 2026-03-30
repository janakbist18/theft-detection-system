from django.contrib import admin
from .models import Product, Sale, SaleItem, TheftAlert

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'barcode', 'price', 'stock', 'created_at']
    search_fields = ['name', 'barcode']
    list_filter = ['created_at']


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ['id', 'total_amount', 'created_at']
    inlines = [SaleItemInline]


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    list_display = ['id', 'sale', 'product', 'quantity', 'price']


@admin.register(TheftAlert)
class TheftAlertAdmin(admin.ModelAdmin):
    list_display = ['id', 'message', 'image', 'created_at', 'is_resolved']
    list_filter = ['is_resolved', 'created_at']
    search_fields = ['message']