from django.urls import path
from . import views

urlpatterns = [
    path('products/', views.product_list, name='product_list'),
    path('billing/', views.billing_view, name='billing'),
    path('billing/remove/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('billing/checkout/', views.checkout_view, name='checkout'),

    path('monitoring/', views.monitoring_page, name='monitoring'),
    path('camera-feed/', views.camera_feed, name='camera_feed'),
    path('capture-image/', views.capture_image, name='capture_image'),

    path('trigger-alert/', views.trigger_alert, name='trigger_alert'),
    path('alerts/', views.alert_list, name='alert_list'),
    path('alerts/resolve/<int:alert_id>/', views.resolve_alert, name='resolve_alert'),
]