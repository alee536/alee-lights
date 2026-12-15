from django.contrib import admin
from django.utils.html import format_html

from .models import ContactInquiry, Product, ProductImage, Testimonial, GalleryImage, HeroSlide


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


@admin.register(ContactInquiry)
class ContactInquiryAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'email', 'phone', 'event_type', 'event_date', 'rental_duration', 'created_at']
    list_filter = ['event_type', 'rental_duration', 'created_at']
    search_fields = ['full_name', 'email', 'phone']
    readonly_fields = ['created_at']
    ordering = ['-created_at']


@admin.register(Product)
class ProductAdmin(ImagePreviewAdmin):
    list_display = ['image_thumbnail', 'name', 'category', 'price_3days', 'price_10days', 'is_featured', 'order']
    list_display_links = ['name']
    list_filter = ['category', 'is_featured']
    list_editable = ['is_featured', 'order']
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


admin.site.site_header = 'AleeLights Control Center'
admin.site.site_title = 'AleeLights Admin'
admin.site.index_title = 'Store overview'
admin.site.index_template = 'admin/index.html'
