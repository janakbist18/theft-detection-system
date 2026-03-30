"""
Store models for inventory, sales, and theft detection.

Models:
- Product: Store inventory items with barcode tracking
- Sale: Transaction records
- SaleItem: Individual items in a sale
- TheftAlert: Suspicious activity alerts with evidence
"""

from django.db import models


class Product(models.Model):
    """Represents a product in store inventory."""

    name = models.CharField(max_length=200, help_text="Product name")
    barcode = models.CharField(
        max_length=100,
        unique=True,
        help_text="Barcode for scanning"
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Price per unit"
    )
    stock = models.PositiveIntegerField(
        default=0,
        help_text="Current stock quantity"
    )
    description = models.TextField(
        blank=True,
        null=True,
        help_text="Product description"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.barcode})"

    def is_in_stock(self):
        """Check if product has stock available."""
        return self.stock > 0


class Sale(models.Model):
    """Represents a sales transaction."""

    created_at = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Total sale amount"
    )

    class Meta:
        verbose_name = "Sale"
        verbose_name_plural = "Sales"
        ordering = ['-created_at']

    def __str__(self):
        return f"Sale #{self.id} - ₨{self.total_amount}"

    def get_item_count(self):
        """Get total number of items in sale."""
        return self.items.aggregate(
            total=models.Sum('quantity')
        )['total'] or 0


class SaleItem(models.Model):
    """Represents a single product line item in a sale."""

    sale = models.ForeignKey(
        Sale,
        on_delete=models.CASCADE,
        related_name='items'
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(
        default=1,
        help_text="Quantity sold"
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Price at time of sale"
    )

    class Meta:
        verbose_name = "Sale Item"
        verbose_name_plural = "Sale Items"

    def get_subtotal(self):
        """Calculate subtotal for this line item."""
        return self.quantity * self.price

    def subtotal(self):
        """Alias for get_subtotal for backward compatibility."""
        return self.get_subtotal()

    def __str__(self):
        return f"{self.product.name} x{self.quantity}"


class TheftAlert(models.Model):
    """Records suspicious activity and theft alerts."""

    message = models.CharField(
        max_length=255,
        help_text="Alert description"
    )
    image = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Path to evidence image"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(
        default=False,
        help_text="Whether alert has been investigated"
    )

    class Meta:
        verbose_name = "Theft Alert"
        verbose_name_plural = "Theft Alerts"
        ordering = ['-created_at']

    def __str__(self):
        status = "✓ Resolved" if self.is_resolved else "⚠ Pending"
        return f"{status} - {self.message[:50]}"