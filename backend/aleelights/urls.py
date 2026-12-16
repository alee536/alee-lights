"""
URL configuration for aleelights project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from core import views as core_views

urlpatterns = [
    path('admin/notifications/', core_views.admin_notification_list, name='admin_notifications'),
    path('admin/notifications/status/', core_views.admin_notification_status, name='admin_notification_status'),
    path(
        'admin/notifications/<int:notification_id>/open/',
        core_views.open_admin_notification,
        name='open_admin_notification',
    ),
    path(
        'admin/notifications/read-all/',
        core_views.mark_admin_notifications_read,
        name='mark_admin_notifications_read',
    ),
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
