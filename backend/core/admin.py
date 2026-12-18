from decimal import Decimal

from django.contrib import admin
from django.core.exceptions import PermissionDenied, ValidationError
from django.forms.models import BaseInlineFormSet
from django.http import FileResponse
from django.urls import path, reverse
from django.utils.html import format_html

from .models import (
    ContactInquiry,
    Product,
    ProductImage,
    Testimonial,
    GalleryImage,
    HeroSlide,
    Quote,
    QuoteItem,
)
from .pdf import build_quote_pdf


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0
    readonly_fields = ['image_thumbnail']

    @admin.display(description='Preview')
    def image_thumbnail(self, obj):
        if not obj or not obj.image:
            return '—'
        return format_html('<img class="alee-admin-thumbnail" src="{}" alt="">', obj.image.url)


class ImagePreviewAdmin(admin.ModelAdmin):
    @admin.display(description='Preview')
    def image_thumbnail(self, obj):
        if not obj.image:
            return '—'
        return format_html('<img class="alee-admin-thumbnail" src="{}" alt="">', obj.image.url)


class QuoteItemInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return

        subtotal = Decimal('0.00')
        item_count = 0
        for form in self.forms:
            if not form.cleaned_data or form.cleaned_data.get('DELETE'):
                continue
            name = form.cleaned_data.get('name')
            if not name:
                continue
            item_count += 1
            subtotal += form.cleaned_data['quantity'] * form.cleaned_data['unit_price']

        if item_count == 0:
            raise ValidationError('Add at least one package or service to the quote.')
        if self.instance.discount_amount > subtotal:
            raise ValidationError('Discount cannot be greater than the quote subtotal.')


class QuoteItemInline(admin.TabularInline):
    model = QuoteItem
    formset = QuoteItemInlineFormSet
    extra = 1
    min_num = 1
    validate_min = True
    fields = ['name', 'description', 'quantity', 'unit_price']


@admin.register(ContactInquiry)
class ContactInquiryAdmin(admin.ModelAdmin):
    list_display = [
        'full_name', 'email', 'phone', 'event_type', 'event_date',
        'rental_duration', 'quote_action', 'created_at',
    ]
    list_filter = ['event_type', 'rental_duration', 'created_at']
    search_fields = ['full_name', 'email', 'phone']
    readonly_fields = ['created_at']
    ordering = ['-created_at']

    @admin.display(description='Quote')
    def quote_action(self, obj):
        try:
            quote = obj.quote
        except Quote.DoesNotExist:
            url = reverse('admin:core_quote_add') + f'?inquiry={obj.pk}'
            label = 'Prepare quote'
        else:
            url = reverse('admin:core_quote_change', args=[quote.pk])
            label = 'Open quote'
        return format_html('<a href="{}">{}</a>', url, label)


@admin.register(Product)
class ProductAdmin(ImagePreviewAdmin):
    list_display = [
        'image_thumbnail',
        'name',
        'category',
        'price_3days',
        'price_5days',
        'price_7days',
        'price_10days',
        'is_featured',
        'order',
    ]
    list_display_links = ['name']
    list_filter = ['category', 'is_featured']
    list_editable = ['price_3days', 'price_5days', 'price_7days', 'price_10days', 'is_featured', 'order']
    search_fields = ['name']
    inlines = [ProductImageInline]


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ['name', 'event_type', 'rating']
    list_filter = ['rating']


@admin.register(GalleryImage)
class GalleryImageAdmin(ImagePreviewAdmin):
    list_display = ['image_thumbnail', 'title', 'category', 'order']
    list_display_links = ['title']
    list_filter = ['category']
    list_editable = ['order']


@admin.register(HeroSlide)
class HeroSlideAdmin(ImagePreviewAdmin):
    list_display = ['image_thumbnail', 'title', 'is_active', 'order']
    list_display_links = ['title']
    list_editable = ['is_active', 'order']


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ['quote_number', 'customer_name', 'event_type', 'total_display', 'valid_until']
    list_filter = ['valid_until', 'created_at']
    search_fields = ['inquiry__full_name', 'inquiry__email', 'event_location']
    readonly_fields = [
        'quote_number',
        'customer_summary',
        'event_summary',
        'subtotal_display',
        'tax_amount_display',
        'total_display',
        'download_pdf_action',
        'email_quote_action',
        'created_at',
        'updated_at',
    ]
    inlines = [QuoteItemInline]
    fieldsets = [
        ('Inquiry', {'fields': ['inquiry', 'customer_summary', 'event_summary']}),
        ('Quote details', {'fields': ['event_location', 'valid_until', 'terms']}),
        ('Pricing adjustments', {'fields': ['discount_amount', 'tax_rate']}),
        ('Totals', {'fields': ['subtotal_display', 'tax_amount_display', 'total_display']}),
        ('Actions', {'fields': ['download_pdf_action', 'email_quote_action']}),
        ('Audit', {'fields': ['quote_number', 'created_at', 'updated_at'], 'classes': ['collapse']}),
    ]

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        inquiry_id = request.GET.get('inquiry')
        if inquiry_id:
            initial['inquiry'] = inquiry_id
        return initial

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'inquiry' and request.resolver_match.url_name == 'core_quote_add':
            kwargs['queryset'] = ContactInquiry.objects.filter(quote__isnull=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                '<path:object_id>/download-pdf/',
                self.admin_site.admin_view(self.download_pdf),
                name='core_quote_pdf',
            ),
        ]
        return custom_urls + urls

    def download_pdf(self, request, object_id):
        quote = self.get_object(request, object_id)
        if quote is None:
            raise PermissionDenied
        if not self.has_view_or_change_permission(request, quote):
            raise PermissionDenied
        pdf = build_quote_pdf(quote)
        filename = f'{quote.quote_number}.pdf'
        return FileResponse(pdf, as_attachment=True, filename=filename, content_type='application/pdf')

    @admin.display(description='Quote #')
    def quote_number(self, obj):
        return obj.quote_number if obj else 'Assigned after saving'

    @admin.display(description='Customer')
    def customer_name(self, obj):
        return obj.inquiry.full_name

    @admin.display(description='Event')
    def event_type(self, obj):
        return obj.inquiry.get_event_type_display()

    @admin.display(description='Customer')
    def customer_summary(self, obj):
        if not obj or not obj.pk:
            return 'Save the quote to see customer details.'
        return format_html(
            '{}<br><a href="mailto:{}">{}</a>',
            obj.inquiry.full_name,
            obj.inquiry.email,
            obj.inquiry.email,
        )

    @admin.display(description='Event details')
    def event_summary(self, obj):
        if not obj or not obj.pk:
            return 'Save the quote to see event details.'
        inquiry = obj.inquiry
        return format_html(
            '{} · {} · {}',
            inquiry.get_event_type_display(),
            inquiry.event_date.strftime('%b %d, %Y'),
            inquiry.get_rental_duration_display(),
        )

    @admin.display(description='Subtotal')
    def subtotal_display(self, obj):
        return f'Rs {obj.subtotal:,.2f}' if obj and obj.pk else 'Rs 0.00'

    @admin.display(description='Tax')
    def tax_amount_display(self, obj):
        return f'Rs {obj.tax_amount:,.2f}' if obj and obj.pk else 'Rs 0.00'

    @admin.display(description='Total')
    def total_display(self, obj):
        return f'Rs {obj.total:,.2f}' if obj and obj.pk else 'Rs 0.00'

    @admin.display(description='Download PDF')
    def download_pdf_action(self, obj):
        if not obj or not obj.pk or not obj.items.exists():
            return 'Save the quote with at least one package to download its PDF.'
        url = reverse('admin:core_quote_pdf', args=[obj.pk])
        return format_html('<a class="button" href="{}">Download quote PDF</a>', url)

    @admin.display(description='Email customer')
    def email_quote_action(self, obj):
        return format_html(
            '<button type="button" disabled title="{}">{}</button>',
            'Email delivery will be enabled after provider setup.',
            'Email quote — setup pending',
        )


admin.site.site_header = 'AleeLights Control Center'
admin.site.site_title = 'AleeLights Admin'
admin.site.index_title = 'Store overview'
admin.site.index_template = 'admin/index.html'
