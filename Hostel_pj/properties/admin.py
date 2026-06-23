# properties/admin.py
"""
Admin configuration for the properties app.
Registers all models with customized admin views for
easy management through Django's admin interface.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import (
    Profile, PropertyType, Property, PropertyImage,
    Favorite, Appointment, Review, Message,
    Notification, PropertyView, Document
)


# ============================================================
# Profile Inline
# Displays profile information directly on the User admin page.
# ============================================================
class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile'
    fields = [
        'role', 'phone', 'address', 'city', 'country',
        'bio', 'avatar', 'is_verified'
    ]


# ============================================================
# Extended User Admin
# Adds the Profile inline to the default User admin.
# ============================================================
class UserAdmin(BaseUserAdmin):
    inlines = (ProfileInline,)


# Unregister the default User admin and register our extended version
admin.site.unregister(User)
admin.site.register(User, UserAdmin)


# ============================================================
# Property Type Admin
# Simple admin view for managing property categories.
# ============================================================
@admin.register(PropertyType)
class PropertyTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon', 'description']
    search_fields = ['name']


# ============================================================
# Property Image Inline
# Shows images directly on the Property admin page.
# ============================================================
class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1
    fields = ['image', 'caption', 'is_primary', 'order']


# ============================================================
# Document Inline
# Shows documents directly on the Property admin page.
# ============================================================
class DocumentInline(admin.TabularInline):
    model = Document
    extra = 0
    fields = ['document_type', 'title', 'file', 'uploaded_by']
    readonly_fields = ['uploaded_by']


# ============================================================
# Property Admin
# Full-featured admin view for managing property listings.
# Includes approval workflow, filtering, and search.
# ============================================================
@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'owner', 'property_type', 'price',
        'city', 'status', 'is_approved', 'created_at'
    ]
    list_filter = [
        'status', 'is_approved', 'property_type',
        'is_for_rent', 'city', 'country'
    ]
    search_fields = ['title', 'description', 'location', 'city']
    list_editable = ['status', 'is_approved']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [PropertyImageInline, DocumentInline]

    fieldsets = (
        ('Basic Information', {
            'fields': (
                'owner', 'title', 'description',
                'property_type', 'price', 'is_for_rent'
            )
        }),
        ('Location', {
            'fields': ('location', 'city', 'country', 'latitude', 'longitude')
        }),
        ('Specifications', {
            'fields': ('bedrooms', 'bathrooms', 'area_sqm', 'amenities')
        }),
        ('Status & Approval', {
            'fields': ('status', 'is_approved')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    actions = ['approve_listings', 'reject_listings']

    def approve_listings(self, request, queryset):
        """Bulk approve selected listings."""
        count = queryset.update(is_approved=True)
        self.message_user(request, f"{count} listing(s) approved.")
    approve_listings.short_description = "Approve selected listings"

    def reject_listings(self, request, queryset):
        """Bulk reject/unpublish selected listings."""
        count = queryset.update(is_approved=False)
        self.message_user(request, f"{count} listing(s) rejected.")
    reject_listings.short_description = "Reject selected listings"


# ============================================================
# Property Image Admin
# Admin view for managing all property images.
# ============================================================
@admin.register(PropertyImage)
class PropertyImageAdmin(admin.ModelAdmin):
    list_display = ['property', 'caption', 'is_primary', 'order', 'created_at']
    list_filter = ['is_primary']
    list_editable = ['is_primary', 'order']


# ============================================================
# Favorite Admin
# View all user favorites for analytics.
# ============================================================
@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'property', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'property__title']


# ============================================================
# Appointment Admin
# Manage property visit appointments.
# ============================================================
@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'property', 'date', 'time',
        'status', 'created_at'
    ]
    list_filter = ['status', 'date']
    search_fields = [
        'user__username', 'property__title'
    ]
    list_editable = ['status']


# ============================================================
# Review Admin
# Manage property reviews and ratings.
# ============================================================
@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['user', 'property', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = [
        'user__username', 'property__title', 'comment'
    ]


# ============================================================
# Message Admin
# Monitor internal messaging system.
# ============================================================
@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = [
        'sender', 'receiver', 'subject',
        'is_read', 'created_at'
    ]
    list_filter = ['is_read', 'created_at']
    search_fields = [
        'sender__username', 'receiver__username',
        'subject', 'content'
    ]


# ============================================================
# Notification Admin
# Manage system notifications.
# ============================================================
@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'notification_type', 'title',
        'is_read', 'created_at'
    ]
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['user__username', 'title', 'message']
    list_editable = ['is_read']


# ============================================================
# Property View Admin
# Analytics view of property traffic.
# ============================================================
@admin.register(PropertyView)
class PropertyViewAdmin(admin.ModelAdmin):
    list_display = ['property', 'user', 'ip_address', 'viewed_at']
    list_filter = ['viewed_at']
    readonly_fields = ['property', 'user', 'ip_address', 'viewed_at']

    def has_add_permission(self, request):
        return False


# ============================================================
# Document Admin
# Manage uploaded property documents.
# ============================================================
@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'document_type', 'property',
        'uploaded_by', 'uploaded_at'
    ]
    list_filter = ['document_type', 'uploaded_at']
    search_fields = ['title', 'property__title']
