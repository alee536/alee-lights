from datetime import timedelta
from decimal import Decimal

from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from cloudinary.models import CloudinaryField


def default_quote_valid_until():
    return timezone.localdate() + timedelta(days=7)


class ContactInquiry(models.Model):
    EVENT_TYPE_CHOICES = [
        ('wedding', 'Wedding'),
        ('birthday', 'Birthday'),
        ('engagement', 'Engagement'),
        ('eid', 'Eid Celebration'),
        ('christmas', 'Christmas'),
        ('corporate', 'Corporate Event'),
        ('other', 'Other'),
    ]

    RENTAL_DURATION_CHOICES = [
        ('1day', '1 Day'),
        ('2days', '2 Days'),
        ('3days', '3 Days'),
        ('5days', '5 Days'),
        ('7days', '7 Days'),
        ('10days', '10 Days'),
        ('custom', 'Custom Duration'),
    ]

    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    event_date = models.DateField()
    event_type = models.CharField(max_length=20, choices=EVENT_TYPE_CHOICES)
    rental_duration = models.CharField(max_length=20, choices=RENTAL_DURATION_CHOICES)
    message = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Contact Inquiry'
        verbose_name_plural = 'Contact Inquiries'

    def __str__(self):
        return f"{self.full_name} - {self.get_event_type_display()} - {self.event_date}"


class AdminNotification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='admin_notifications',
    )
    inquiry = models.ForeignKey(
        ContactInquiry,
        on_delete=models.CASCADE,
        related_name='admin_notifications',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'inquiry'], name='unique_admin_inquiry_notification'),
        ]

    def __str__(self):
        return f'Inquiry from {self.inquiry.full_name}'


class Quote(models.Model):
    inquiry = models.OneToOneField(
        ContactInquiry,
        on_delete=models.CASCADE,
        related_name='quote',
    )
    event_location = models.CharField(max_length=300, blank=True)
    valid_until = models.DateField(default=default_quote_valid_until)
    discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[
            MinValueValidator(Decimal('0.00')),
            MaxValueValidator(Decimal('100.00')),
        ],
        help_text='Optional tax percentage. Leave at 0 if not applicable.',
    )
    terms = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'Quote for {self.inquiry.full_name}'

    @property
    def quote_number(self):
        year = self.created_at.year if self.created_at else timezone.localdate().year
        return f'AL-{year}-{self.pk:05d}' if self.pk else 'Draft'

    @property
    def subtotal(self):
        return sum((item.line_total for item in self.items.all()), Decimal('0.00'))

    @property
    def taxable_amount(self):
        return max(self.subtotal - self.discount_amount, Decimal('0.00'))

    @property
    def tax_amount(self):
        return (self.taxable_amount * self.tax_rate / Decimal('100')).quantize(Decimal('0.01'))

    @property
    def total(self):
        return self.taxable_amount + self.tax_amount


class QuoteItem(models.Model):
    quote = models.ForeignKey(Quote, on_delete=models.CASCADE, related_name='items')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    quantity = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('1.00'),
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Amount in PKR.',
    )

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return self.name

    @property
    def line_total(self):
        return (self.quantity * self.unit_price).quantize(Decimal('0.01'))


class Product(models.Model):
    CATEGORY_CHOICES = [
        ('Wedding', 'Wedding'),
        ('Birthday', 'Birthday'),
        ('Christmas', 'Christmas'),
        ('Eid', 'Eid'),
        ('Corporate', 'Corporate'),
    ]

    name = models.CharField(max_length=200)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    image = CloudinaryField('image', folder='products/')
    description = models.TextField()
    price_3days = models.PositiveIntegerField(verbose_name='Price (3 Days)')
    price_5days = models.PositiveIntegerField(verbose_name='Price (5 Days)')
    price_7days = models.PositiveIntegerField(verbose_name='Price (7 Days)')
    price_10days = models.PositiveIntegerField(verbose_name='Price (10 Days)')
    spec_lights = models.CharField(max_length=100, verbose_name='Lights')
    spec_coverage = models.CharField(max_length=100, verbose_name='Coverage')
    spec_style = models.CharField(max_length=100, verbose_name='Style')
    is_featured = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = CloudinaryField('image', folder='products/')
    caption = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.product.name} - Image {self.order}"


class Testimonial(models.Model):
    name = models.CharField(max_length=200)
    event_type = models.CharField(max_length=100)
    rating = models.PositiveIntegerField(default=5)
    testimonial = models.TextField()
    image = CloudinaryField('image', folder='testimonials/', blank=True)

    def __str__(self):
        return f"{self.name} - {self.event_type}"


class GalleryImage(models.Model):
    CATEGORY_CHOICES = [
        ('Wedding', 'Wedding'),
        ('Birthday', 'Birthday'),
        ('Christmas', 'Christmas'),
        ('Eid', 'Eid'),
        ('Corporate', 'Corporate'),
    ]

    title = models.CharField(max_length=200)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    image = CloudinaryField('image', folder='gallery/')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.title} ({self.category})"


class HeroSlide(models.Model):
    title = models.CharField(max_length=300)
    subtitle = models.CharField(max_length=300)
    image = CloudinaryField('image', folder='hero/')
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.title
