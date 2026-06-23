# properties/urls.py
"""
URL configuration for the properties app.
Maps URL patterns to view functions with named routes
for easy template reference using {% url 'properties:name' %}.
"""

from django.urls import path
from . import views

# App namespace: allows {% url 'properties:home' %} in templates
app_name = 'properties'

urlpatterns = [
    # ============================================================
    # PUBLIC PAGES
    # Home, property listings, detail pages, and tools.
    # ============================================================
    path('', views.home_view, name='home'),
    path('properties/', views.property_list_view, name='property_list'),
    path('properties/<uuid:pk>/', views.property_detail_view, name='property_detail'),

    # Mortgage calculator and currency converter (public tools)
    path('tools/mortgage/', views.mortgage_calculator_view, name='mortgage_calculator'),
    path('tools/currency/', views.currency_converter_view, name='currency_converter'),

    # ============================================================
    # AUTHENTICATION
    # Registration, login, logout, password reset.
    # ============================================================
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('password-reset/', views.password_reset_view, name='password_reset'),

    # ============================================================
    # USER PROFILE
    # View and edit profile information.
    # ============================================================
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),

    # ============================================================
    # PROPERTY CRUD
    # Create, edit, and delete property listings (agents only).
    # ============================================================
    path('property/create/', views.property_create_view, name='property_create'),
    path('property/<uuid:pk>/edit/', views.property_edit_view, name='property_edit'),
    path('property/<uuid:pk>/delete/', views.property_delete_view, name='property_delete'),

    # ============================================================
    # FAVORITES / WISHLIST
    # Toggle and view favorite properties.
    # ============================================================
    path('property/<uuid:pk>/favorite/', views.toggle_favorite_view, name='toggle_favorite'),
    path('favorites/', views.favorites_view, name='favorites'),

    # ============================================================
    # PROPERTY COMPARISON
    # Compare multiple properties side by side.
    # ============================================================
    path('compare/', views.compare_view, name='compare'),

    # ============================================================
    # REVIEWS
    # Add reviews and ratings to properties.
    # ============================================================
    path('property/<uuid:pk>/review/', views.add_review_view, name='add_review'),

    # ============================================================
    # APPOINTMENTS / VISITS
    # Book and manage property visits.
    # ============================================================
    path('property/<uuid:pk>/book/', views.book_appointment_view, name='book_appointment'),
    path('appointments/', views.manage_appointments_view, name='manage_appointments'),
    path('appointments/<int:pk>/<str:action>/', views.update_appointment_view, name='update_appointment'),

    # ============================================================
    # MESSAGING
    # Internal messaging between buyers and agents.
    # ============================================================
    path('messages/inbox/', views.inbox_view, name='inbox'),
    path('messages/send/<int:recipient_id>/', views.send_message_view, name='send_message'),
    path('messages/send/<int:recipient_id>/<uuid:property_id>/', views.send_message_view, name='send_message_about'),
    path('messages/conversation/<int:user_id>/', views.conversation_view, name='conversation'),

    # ============================================================
    # NOTIFICATIONS
    # View and manage system notifications.
    # ============================================================
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/<int:pk>/read/', views.mark_notification_read_view, name='mark_notification_read'),
    path('notifications/read-all/', views.mark_all_notifications_read_view, name='mark_all_read'),

    # ============================================================
    # AGENT DASHBOARD
    # Analytics, listings management, and inquiries.
    # ============================================================
    path('dashboard/agent/', views.agent_dashboard_view, name='agent_dashboard'),
    path('property/<uuid:pk>/analytics/', views.property_analytics_view, name='property_analytics'),

    # ============================================================
    # ADMIN DASHBOARD
    # User management, listing approvals, and reports.
    # ============================================================
    path('dashboard/admin/', views.admin_dashboard_view, name='admin_dashboard'),
    path('property/<uuid:pk>/approve/', views.approve_listing_view, name='approve_listing'),
    path('property/<uuid:pk>/reject/', views.reject_listing_view, name='reject_listing'),

    # ============================================================
    # DOCUMENT MANAGEMENT
    # Upload property documents and generate lease agreements.
    # ============================================================
    path('property/<uuid:property_pk>/upload-document/', views.upload_document_view, name='upload_document'),
    path('property/<uuid:property_pk>/generate-lease/', views.generate_lease_view, name='generate_lease'),

    # ============================================================
    # AJAX ENDPOINTS
    # For dynamic frontend interactions.
    # ============================================================
    path('api/check-availability/', views.check_availability_view, name='check_availability'),
]
