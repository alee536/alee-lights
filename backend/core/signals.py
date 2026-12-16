from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import AdminNotification, ContactInquiry


@receiver(post_save, sender=ContactInquiry)
def notify_staff_of_new_inquiry(sender, instance, created, **kwargs):
    if not created:
        return

    staff_users = get_user_model().objects.filter(is_active=True, is_staff=True)
    AdminNotification.objects.bulk_create(
        [
            AdminNotification(user=user, inquiry=instance)
            for user in staff_users.iterator()
        ],
        ignore_conflicts=True,
    )
