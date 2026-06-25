# properties/admin.py
"""
Django admin configuration for all property models.
Provides customized list views, filters, inline editing,
and bulk actions (approve/reject listings).
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import (
    UserProfile, PropertyType, Property, PropertyImage,
    Favorite, Appointment, Review, Message, Notification,
    PropertyView, Document
)


# ============================================================
# UserProfile inline on the User admin page
# ============================================================
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'


class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


# ============================================================
# PropertyType
# ============================================================
@admin.register(PropertyType)
class PropertyTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon']
    search_fields = ['name']


# ============================================================
# Property — full-featured admin with approval workflow
# ============================================================
class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1


class DocumentInline(admin.TabularInline):
    model = Document
    extra = 0
    readonly_fields = ['uploaded_by']


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ['title', 'owner', 'property_type', 'price', 'city', 'status', 'is_approved', 'created_at']
    list_filter = ['status', 'is_approved', 'property_type', 'is_for_rent', 'city']
    search_fields = ['title', 'description', 'location', 'city']
    list_editable = ['status', 'is_approved']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [PropertyImageInline, DocumentInline]

    fieldsets = (
        ('Basic Info', {'fields': ('owner', 'title', 'description', 'property_type', 'price', 'is_for_rent')}),
        ('Location', {'fields': ('location', 'city', 'country', 'latitude', 'longitude')}),
        ('Specs', {'fields': ('bedrooms', 'bathrooms', 'area_sqm', 'amenities')}),
        ('Status', {'fields': ('status', 'is_approved')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    actions = ['bulk_approve', 'bulk_reject']

    @admin.action(description="Approve selected listings")
    def bulk_approve(self, request, queryset):
        count = queryset.update(is_approved=True)
        self.message_user(request, f"{count} listing(s) approved.")

    @admin.action(description="Reject selected listings")
    def bulk_reject(self, request, queryset):
        count = queryset.update(is_approved=False)
        self.message_user(request, f"{count} listing(s) rejected.")


# ============================================================
# Remaining models — straightforward admin registrations
# ============================================================
@admin.register(PropertyImage)
class PropertyImageAdmin(admin.ModelAdmin):
    list_display = ['property', 'caption', 'is_primary', 'order']
    list_editable = ['is_primary', 'order']


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'property', 'created_at']


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ['user', 'property', 'date', 'time', 'status', 'created_at']
    list_filter = ['status', 'date']
    list_editable = ['status']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['user', 'property', 'rating', 'created_at']
    list_filter = ['rating']


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['sender', 'receiver', 'subject', 'is_read', 'created_at']
    list_filter = ['is_read']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'notification_type', 'title', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read']
    list_editable = ['is_read']


@admin.register(PropertyView)
class PropertyViewAdmin(admin.ModelAdmin):
    list_display = ['property', 'user', 'ip_address', 'viewed_at']
    readonly_fields = ['property', 'user', 'ip_address', 'viewed_at']

    def has_add_permission(self, request):
        return False


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ['title', 'document_type', 'property', 'uploaded_by', 'uploaded_at']
    list_filter = ['document_type']
