# properties/models.py
"""
Models for the Real Estate platform.
Defines all database tables: User profiles, Properties, Property types,
images, favorites, appointments, reviews, messages, notifications, and views.

Each model includes verbose_name for admin readability and __str__
methods for debugging.
"""

import uuid
from django.db import models
from django.db.models import Avg
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


# ============================================================
# PROFILE MODEL
# Extends Django's built-in User with role-based fields.
# Each user gets one Profile automatically via signals.
# ============================================================
class Profile(models.Model):
    """User profile with role-based access control."""

    # Role choices determine what actions a user can perform
    ROLE_CHOICES = [
        ('buyer', 'Buyer/Tenant'),
        ('agent', 'Agent/Owner'),
        ('admin', 'Administrator'),
    ]

    # Link to Django's built-in User model (one-to-one relationship)
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        default='buyer',
        help_text="Determines user permissions and dashboard features"
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        help_text="Contact phone number"
    )
    address = models.CharField(
        max_length=255,
        blank=True,
        help_text="Physical address"
    )
    city = models.CharField(
        max_length=100,
        blank=True,
        help_text="City of residence"
    )
    country = models.CharField(
        max_length=100,
        blank=True,
        default='Cameroon',
        help_text="Country of residence"
    )
    bio = models.TextField(
        blank=True,
        help_text="Short biography or description"
    )
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        help_text="Profile picture"
    )
    is_verified = models.BooleanField(
        default=False,
        help_text="Whether the agent/owner identity has been verified"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Profile'
        verbose_name_plural = 'Profiles'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"

    # Convenience properties for role checking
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
# PROPERTY TYPE MODEL
# Categorizes properties (House, Apartment, Land, Office, etc.)
# ============================================================
class PropertyType(models.Model):
    """Categories for property listings."""

    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="Property category name (e.g., House, Apartment)"
    )
    icon = models.CharField(
        max_length=50,
        blank=True,
        help_text="CSS icon class name for frontend display"
    )
    description = models.TextField(
        blank=True,
        help_text="Description of this property type"
    )

    class Meta:
        verbose_name = 'Property Type'
        verbose_name_plural = 'Property Types'
        ordering = ['name']

    def __str__(self):
        return self.name


# ============================================================
# PROPERTY MODEL
# Core model storing all property listing details.
# Properties start as unapproved and must be reviewed by admin.
# ============================================================
class Property(models.Model):
    """A property listing posted by an agent or owner."""

    # Status choices control listing visibility
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('sold', 'Sold'),
        ('rented', 'Rented'),
    ]

    # Unique ID for public-facing URLs
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    # Foreign key to the user who created this listing
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='properties'
    )

    # Property classification
    property_type = models.ForeignKey(
        PropertyType,
        on_delete=models.SET_NULL,
        null=True,
        related_name='properties'
    )

    # Core listing information
    title = models.CharField(
        max_length=200,
        help_text="Compelling title for the listing"
    )
    description = models.TextField(
        help_text="Detailed description of the property"
    )
    price = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Listing price in local currency"
    )

    # Location fields
    location = models.CharField(
        max_length=255,
        help_text="Specific address or area name"
    )
    city = models.CharField(
        max_length=100,
        help_text="City where the property is located"
    )
    country = models.CharField(
        max_length=100,
        default='Cameroon'
    )

    # Property specifications
    bedrooms = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(50)],
        help_text="Number of bedrooms"
    )
    bathrooms = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(30)],
        help_text="Number of bathrooms"
    )
    area_sqm = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Total area in square meters"
    )

    # Listing status
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='available'
    )

    # Approval workflow: new listings must be approved by admin
    is_approved = models.BooleanField(
        default=False,
        help_text="Admin must approve before listing goes public"
    )

    # Amenities stored as JSON-like comma-separated for simplicity
    amenities = models.TextField(
        blank=True,
        help_text="Comma-separated list of amenities (e.g., Pool, Garage, Garden)"
    )

    # Map coordinates for OpenStreetMap integration
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    # Price per month for rental listings
    is_for_rent = models.BooleanField(
        default=False,
        help_text="True if this is a rental listing"
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Property'
        verbose_name_plural = 'Properties'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'is_approved']),
            models.Index(fields=['city']),
            models.Index(fields=['price']),
            models.Index(fields=['property_type']),
        ]

    def __str__(self):
        return f"{self.title} - {self.city}"

    @property
    def primary_image(self):
        """Returns the primary image or the first available image."""
        img = self.images.filter(is_primary=True).first()
        if not img:
            img = self.images.first()
        return img

    @property
    def amenities_list(self):
        """Converts comma-separated amenities into a list."""
        if self.amenities:
            return [a.strip() for a in self.amenities.split(',') if a.strip()]
        return []

    @property
    def view_count(self):
        """Returns total number of views for this property."""
        return self.views.count()

    @property
    def favorite_count(self):
        """Returns how many users favorited this property."""
        return self.favorites.count()

    @property
    def average_rating(self):
        """Calculates average rating from all reviews (single DB query)."""
        result = self.reviews.aggregate(avg=Avg('rating'))
        return round(result['avg'], 1) if result['avg'] else 0


# ============================================================
# PROPERTY IMAGE MODEL
# Stores multiple images per property, one marked as primary.
# ============================================================
class PropertyImage(models.Model):
    """An image attached to a property listing."""

    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='images'
    )
    image = models.ImageField(
        upload_to='properties/%Y/%m/',
        help_text="Property photo"
    )
    caption = models.CharField(
        max_length=255,
        blank=True,
        help_text="Optional description of the image"
    )
    is_primary = models.BooleanField(
        default=False,
        help_text="Mark as the main listing image"
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text="Display order (lower numbers first)"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Property Image'
        verbose_name_plural = 'Property Images'
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"Image for {self.property.title} ({'Primary' if self.is_primary else 'Secondary'})"


# ============================================================
# FAVORITE / WISHLIST MODEL
# Allows users to bookmark properties for later review.
# ============================================================
class Favorite(models.Model):
    """User's saved/bookmarked properties (wishlist)."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='favorites'
    )
    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='favorites'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Favorite'
        verbose_name_plural = 'Favorites'
        # Prevent duplicate favorites for the same user and property
        unique_together = ('user', 'property')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} saved {self.property.title}"


# ============================================================
# APPOINTMENT MODEL
# Handles property visit scheduling between buyers and agents.
# ============================================================
class Appointment(models.Model):
    """Property visit appointment request."""

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='appointments'
    )
    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='appointments'
    )
    date = models.DateField(
        help_text="Requested visit date"
    )
    time = models.TimeField(
        help_text="Requested visit time"
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='pending'
    )
    notes = models.TextField(
        blank=True,
        help_text="Additional notes or special requests"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Appointment'
        verbose_name_plural = 'Appointments'
        ordering = ['-date', '-time']

    def __str__(self):
        return f"Visit: {self.user.username} -> {self.property.title} on {self.date}"


# ============================================================
# REVIEW MODEL
# Users can rate properties and leave comments.
# ============================================================
class Review(models.Model):
    """User review and rating for a property."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reviews'
    )
    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='reviews'
    )
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Rating from 1 to 5 stars"
    )
    comment = models.TextField(
        help_text="Written review of the property"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Review'
        verbose_name_plural = 'Reviews'
        # One review per user per property
        unique_together = ('user', 'property')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} rated {self.property.title}: {self.rating}/5"


# ============================================================
# MESSAGE MODEL
# Internal messaging system between buyers and agents.
# ============================================================
class Message(models.Model):
    """Direct message between users about a property."""

    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sent_messages'
    )
    receiver = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='received_messages'
    )
    property = models.ForeignKey(
        Property,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='messages',
        help_text="Related property (optional)"
    )
    subject = models.CharField(
        max_length=200,
        blank=True,
        help_text="Message subject line"
    )
    content = models.TextField(
        help_text="Message body"
    )
    is_read = models.BooleanField(
        default=False,
        help_text="Whether the receiver has read this message"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Message'
        verbose_name_plural = 'Messages'
        ordering = ['-created_at']

    def __str__(self):
        return f"From {self.sender.username} to {self.receiver.username}"


# ============================================================
# NOTIFICATION MODEL
# System notifications for various events (new matches,
# appointment confirmations, price changes, etc.)
# ============================================================
class Notification(models.Model):
    """System notification for user events."""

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

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    notification_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default='general'
    )
    title = models.CharField(
        max_length=200,
        help_text="Notification headline"
    )
    message = models.TextField(
        help_text="Notification body content"
    )
    is_read = models.BooleanField(
        default=False,
        help_text="Whether the user has seen this notification"
    )
    # Optional link to related content
    link = models.CharField(
        max_length=255,
        blank=True,
        help_text="URL to navigate to when notification is clicked"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} -> {self.user.username}"


# ============================================================
# PROPERTY VIEW MODEL
# Tracks how many times a property listing is viewed.
# Used for analytics dashboard and recommendation engine.
# ============================================================
class PropertyView(models.Model):
    """Tracks views on property listings for analytics."""

    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='views'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='property_views',
        help_text="Logged-in user who viewed (null for anonymous)"
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of the viewer"
    )
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Property View'
        verbose_name_plural = 'Property Views'
        ordering = ['-viewed_at']

    def __str__(self):
        viewer = self.user.username if self.user else self.ip_address or 'Unknown'
        return f"View: {self.property.title} by {viewer}"


# ============================================================
# DOCUMENT MODEL
# Stores legal documents related to properties (deeds,
# contracts, ownership certificates, lease agreements).
# ============================================================
class Document(models.Model):
    """Uploaded documents for a property listing."""

    TYPE_CHOICES = [
        ('deed', 'Property Deed'),
        ('contract', 'Contract'),
        ('certificate', 'Ownership Certificate'),
        ('lease', 'Lease Agreement'),
        ('other', 'Other'),
    ]

    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='documents'
    )
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )
    document_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default='other'
    )
    title = models.CharField(
        max_length=200,
        help_text="Document title"
    )
    file = models.FileField(
        upload_to='documents/%Y/%m/',
        help_text="Uploaded document file"
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Document'
        verbose_name_plural = 'Documents'
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.title} ({self.get_document_type_display()}) for {self.property.title}"
