from datetime import timedelta

from django import template
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone

from core.models import ContactInquiry, GalleryImage, HeroSlide, Product, Testimonial


register = template.Library()


@register.simple_tag
def dashboard_data(user):
    models = {
        'inquiries': ContactInquiry,
        'products': Product,
        'testimonials': Testimonial,
        'gallery': GalleryImage,
        'slides': HeroSlide,
    }
    data = {}

    def can_view(model):
        model_name = model._meta.model_name
        return user.has_perm(f'core.view_{model_name}') or user.has_perm(
            f'core.change_{model_name}'
        )

    for key, model in models.items():
        data[key] = model.objects.count() if can_view(model) else None

    if data['inquiries'] is not None:
        today = timezone.localdate()
        week_start = today - timedelta(days=6)
        daily_counts = {
            entry['day']: entry['count']
            for entry in ContactInquiry.objects.filter(
                created_at__date__gte=week_start,
                created_at__date__lte=today,
            )
            .annotate(day=TruncDate('created_at'))
            .values('day')
            .annotate(count=Count('pk'))
            .order_by('day')
        }
        peak_count = max(daily_counts.values(), default=0)
        data['inquiries_this_month'] = ContactInquiry.objects.filter(
            created_at__year=today.year,
            created_at__month=today.month,
        ).count()
        data['inquiry_activity'] = []
        for offset in range(7):
            day = week_start + timedelta(days=offset)
            count = daily_counts.get(day, 0)
            data['inquiry_activity'].append({
                'date': day,
                'label': day.strftime('%a'),
                'count': count,
                'height': max(8, round(count / peak_count * 100)) if peak_count else 8,
            })
        data['recent_inquiries'] = ContactInquiry.objects.all()[:5]
    else:
        data['inquiries_this_month'] = None
        data['inquiry_activity'] = []
        data['recent_inquiries'] = []

    if data['products'] is not None:
        data['featured_products'] = Product.objects.filter(is_featured=True).count()
    else:
        data['featured_products'] = None

    if data['slides'] is not None:
        active_slides = HeroSlide.objects.filter(is_active=True)
        data['active_slides'] = active_slides.count()
        data['featured_slide'] = active_slides.first()
    else:
        data['active_slides'] = None
        data['featured_slide'] = None

    data['gallery_preview'] = GalleryImage.objects.all()[:4] if data['gallery'] is not None else []

    return data
