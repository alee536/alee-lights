from .models import AdminNotification


def admin_notifications(request):
    user = getattr(request, 'user', None)
    if (
        not request.path.startswith('/admin/')
        or not user
        or not user.is_authenticated
        or not user.is_staff
        or not user.has_perm('core.view_contactinquiry')
    ):
        return {}

    notifications = AdminNotification.objects.filter(user=user)
    return {
        'admin_unread_count': notifications.filter(read_at__isnull=True).count(),
        'admin_recent_notifications': notifications.select_related('inquiry')[:6],
    }
