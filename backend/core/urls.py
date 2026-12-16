from django.urls import path
from . import views

urlpatterns = [
    path('health/', views.health_check, name='health_check'),
    path('admin-password-reset/', views.reset_admin_password, name='reset_admin_password'),
    path('', views.home, name='home'),
    path('product/<int:pk>/', views.product_detail, name='product_detail'),
    path('api/contact/', views.submit_inquiry, name='submit_inquiry'),
]
