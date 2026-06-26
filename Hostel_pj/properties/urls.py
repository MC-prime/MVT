# properties/urls.py
"""
URL routing for the properties app.
Namespace: 'properties' — templates use {% url 'properties:name' %}.
"""

from django.urls import path
from . import views

app_name = 'properties'

urlpatterns = [
    # ── Public pages ──────────────────────────────────────────
    path('', views.home_view, name='home'),
    path('properties/', views.property_list_view, name='property_list'),
    path('properties/<uuid:pk>/', views.property_detail_view, name='property_detail'),
    path('tools/mortgage/', views.mortgage_calculator_view, name='mortgage_calculator'),
    path('tools/currency/', views.currency_converter_view, name='currency_converter'),

    # ── Authentication ────────────────────────────────────────
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('password-reset/', views.password_reset_view, name='password_reset'),

    # ── Profile ───────────────────────────────────────────────
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),

    # ── Dashboards ────────────────────────────────────────────
    path('dashboard/buyer/', views.buyer_dashboard_view, name='buyer_dashboard'),
    path('dashboard/agent/', views.agent_dashboard_view, name='agent_dashboard'),
    path('dashboard/admin/', views.admin_dashboard_view, name='admin_dashboard'),

    # ── Property CRUD ─────────────────────────────────────────
    path('property/create/', views.property_create_view, name='property_create'),
    path('property/<uuid:pk>/edit/', views.property_edit_view, name='property_edit'),
    path('property/<uuid:pk>/delete/', views.property_delete_view, name='property_delete'),

    # ── Admin actions ─────────────────────────────────────────
    path('admin/listing/<uuid:pk>/approve/', views.approve_listing_view, name='approve_listing'),
    path('admin/listing/<uuid:pk>/reject/', views.reject_listing_view, name='reject_listing'),
    path('admin/user/<int:pk>/suspend/', views.suspend_user_view, name='suspend_user'),
    path('admin/user/<int:pk>/unsuspend/', views.unsuspend_user_view, name='unsuspend_user'),
    path('admin/listing/<uuid:pk>/delete/', views.admin_delete_property_view, name='admin_delete_property'),

    # ── Favorites ─────────────────────────────────────────────
    path('property/<uuid:pk>/favorite/', views.toggle_favorite_view, name='toggle_favorite'),
    path('favorites/', views.favorites_view, name='favorites'),

    # ── Reviews ───────────────────────────────────────────────
    path('property/<uuid:pk>/review/', views.add_review_view, name='add_review'),

    # ── Appointments ──────────────────────────────────────────
    path('property/<uuid:pk>/book/', views.book_appointment_view, name='book_appointment'),
    path('appointments/', views.manage_appointments_view, name='manage_appointments'),
    path('appointments/<int:pk>/<str:action>/', views.update_appointment_view, name='update_appointment'),

    # ── Messaging ─────────────────────────────────────────────
    path('messages/inbox/', views.inbox_view, name='inbox'),
    path('messages/send/<int:recipient_id>/', views.send_message_view, name='send_message'),
    path('messages/send/<int:recipient_id>/<uuid:property_id>/', views.send_message_view, name='send_message_about'),
    path('messages/conversation/<int:user_id>/', views.conversation_view, name='conversation'),

    # ── Notifications ─────────────────────────────────────────
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/<int:pk>/read/', views.mark_notification_read_view, name='mark_notification_read'),
    path('notifications/read-all/', views.mark_all_notifications_read_view, name='mark_all_read'),

    # ── Documents & lease ─────────────────────────────────────
    path('property/<uuid:property_pk>/upload-document/', views.upload_document_view, name='upload_document'),
    path('property/<uuid:property_pk>/generate-lease/', views.generate_lease_view, name='generate_lease'),

    # ── Analytics ─────────────────────────────────────────────
    path('property/<uuid:pk>/analytics/', views.property_analytics_view, name='property_analytics'),

    # ── AJAX ──────────────────────────────────────────────────
    path('api/check-availability/', views.check_availability_view, name='check_availability'),
]
