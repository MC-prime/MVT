# properties/models.py
"""
All database models for the Real Estate platform.

Models:
  UserProfile   — extends Django User with role, phone, avatar, etc.
  PropertyType  — categories (House, Apartment, Land, Office…)
  Property      — the core listing: title, price, location, specs
  PropertyImage — multiple photos per listing, one marked primary
  Favorite      — user bookmarked properties (wishlist)
  Appointment   — property visit scheduling between buyer and agent
  Review        — user ratings + comments on properties
  Message       — direct buyer ↔ agent chat
  Notification  — system alerts (appointment, listing, message…)
  PropertyView  — per-view analytics record
  Document      — legal docs attached to a property
"""

import uuid
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


# ============================================================
# USER PROFILE
# One-to-one extension of Django's built-in User model.
# Stores role, contact info, avatar, and verification status.
# ============================================================
class UserProfile(models.Model):
    """Extended user profile with role-based access."""

    ROLE_CHOICES = [
        ('buyer', 'Buyer / Tenant'),
        ('agent', 'Agent / Owner'),
        ('admin', 'Administrator'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='buyer')
    phone = models.CharField(max_length=20, blank=True)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True, default='Cameroon')
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    is_verified = models.BooleanField(default=False, help_text="Agent identity verified by admin")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"

    # ---- convenience role checks ----
    @property
    def is_agent(self):
        return self.role == 'agent'

    @property
    def is_buyer(self):
        return self.role == 'buyer'

    @property
    def is_admin_user(self):
        return self.role == 'admin'


# ============================================================
# PROPERTY TYPE
# Simple taxonomy: House, Apartment, Land, Office, Villa, etc.
# ============================================================
class PropertyType(models.Model):
    """Category label for property listings."""

    name = models.CharField(max_length=100, unique=True)
    icon = models.CharField(max_length=50, blank=True, help_text="CSS icon class, e.g. bi-house-door")
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


# ============================================================
# PROPERTY
# Core listing model.  New listings start unapproved; admin
# must approve before they become publicly visible.
# ============================================================
class Property(models.Model):
    """A property listing posted by an agent or owner."""

    STATUS_CHOICES = [
        ('available', 'Available'),
        ('sold', 'Sold'),
        ('rented', 'Rented'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='properties')
    property_type = models.ForeignKey(PropertyType, on_delete=models.SET_NULL, null=True, related_name='properties')

    # Core fields
    title = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])

    # Location
    location = models.CharField(max_length=255, help_text="Street address or area name")
    city = models.CharField(max_length=100)
    country = models.CharField(max_length=100, default='Cameroon')

    # Specifications
    bedrooms = models.PositiveIntegerField(default=0, validators=[MaxValueValidator(50)])
    bathrooms = models.PositiveIntegerField(default=0, validators=[MaxValueValidator(30)])
    area_sqm = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], help_text="Area in square meters")

    # Status & approval
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='available')
    is_approved = models.BooleanField(default=False, help_text="Admin must approve before public listing")

    # Rental flag
    is_for_rent = models.BooleanField(default=False)

    # Comma-separated amenity list (simple approach)
    amenities = models.TextField(blank=True, help_text="Comma-separated, e.g. Pool, Garage, AC")

    # Map coordinates for OpenStreetMap
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'is_approved']),
            models.Index(fields=['city']),
            models.Index(fields=['price']),
            models.Index(fields=['property_type']),
        ]

    def __str__(self):
        return f"{self.title} — {self.city}"

    # ---- computed properties ----
    @property
    def primary_image(self):
        """Return the primary photo, or the first one available."""
        img = self.images.filter(is_primary=True).first()
        return img or self.images.first()

    @property
    def amenities_list(self):
        """Split the comma-separated string into a clean list."""
        return [a.strip() for a in self.amenities.split(',') if a.strip()] if self.amenities else []

    @property
    def view_count(self):
        return self.views.count()

    @property
    def favorite_count(self):
        return self.favorites.count()

    @property
    def average_rating(self):
        """Single-query average via Django ORM aggregation."""
        from django.db.models import Avg
        result = self.reviews.aggregate(avg=Avg('rating'))
        return round(result['avg'], 1) if result['avg'] else 0


# ============================================================
# PROPERTY IMAGE
# Multiple images per property; `is_primary` marks the cover.
# ============================================================
class PropertyImage(models.Model):
    """A photo attached to a property listing."""

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='properties/%Y/%m/')
    caption = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"Image for {self.property.title} ({'Primary' if self.is_primary else 'Alt'})"


# ============================================================
# FAVORITE / WISHLIST
# Users bookmark properties they're interested in.
# ============================================================
class Favorite(models.Model):
    """A user's saved property bookmark."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='favorites')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'property')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} ♥ {self.property.title}"


# ============================================================
# APPOINTMENT
# Visit scheduling between a buyer and a property owner.
# ============================================================
class Appointment(models.Model):
    """A property visit request."""

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='appointments')
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='appointments')
    date = models.DateField()
    time = models.TimeField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-time']

    def __str__(self):
        return f"{self.user.username} → {self.property.title} ({self.date})"


# ============================================================
# REVIEW
# One review per user per property.  Includes rating (1-5).
# ============================================================
class Review(models.Model):
    """User review and rating for a property."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'property')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} → {self.property.title} ({self.rating}/5)"


# ============================================================
# MESSAGE
# Direct messages between buyers and agents, optionally about
# a specific property.
# ============================================================
class Message(models.Model):
    """Direct message between two users."""

    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    property = models.ForeignKey(Property, on_delete=models.SET_NULL, null=True, blank=True, related_name='messages')
    subject = models.CharField(max_length=200, blank=True)
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.sender.username} → {self.receiver.username}"


# ============================================================
# NOTIFICATION
# System-generated alerts for events like appointment updates,
# new messages, listing approvals, etc.
# ============================================================
class Notification(models.Model):
    """A system notification for a user."""

    TYPE_CHOICES = [
        ('property_match', 'New Property Match'),
        ('appointment', 'Appointment Update'),
        ('price_change', 'Price Change'),
        ('message', 'New Message'),
        ('listing_approved', 'Listing Approved'),
        ('listing_rejected', 'Listing Rejected'),
        ('review', 'New Review'),
        ('general', 'General'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='general')
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=255, blank=True, help_text="URL path to navigate to")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} → {self.user.username}"


# ============================================================
# PROPERTY VIEW
# Tracks every view for analytics (agent dashboard, reports).
# ============================================================
class PropertyView(models.Model):
    """A single view record on a property listing."""

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='views')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='property_views')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-viewed_at']

    def __str__(self):
        who = self.user.username if self.user else self.ip_address or 'anon'
        return f"View: {self.property.title} by {who}"


# ============================================================
# DOCUMENT
# Legal documents uploaded against a property (deeds, contracts,
# certificates, lease agreements).
# ============================================================
class Document(models.Model):
    """An uploaded document for a property listing."""

    TYPE_CHOICES = [
        ('deed', 'Property Deed'),
        ('contract', 'Contract'),
        ('certificate', 'Ownership Certificate'),
        ('lease', 'Lease Agreement'),
        ('other', 'Other'),
    ]

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='documents')
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    document_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='other')
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='documents/%Y/%m/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.title} ({self.get_document_type_display()})"
