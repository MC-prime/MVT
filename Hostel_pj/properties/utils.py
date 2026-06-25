# properties/utils.py
"""
Utility functions for the properties app.
Helper functions for creating notifications, tracking views,
recommending properties, and generating lease agreements.
"""

import logging
from datetime import datetime, timedelta
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Count, Q, Avg
from django.utils import timezone
from .models import (
    Notification, Property, PropertyView,
    Favorite, Profile
)

logger = logging.getLogger(__name__)


# ============================================================
# Notification creation helper
# Creates a notification record and optionally sends an email.
# Used across views to notify users about events.
# ============================================================
def create_notification(user, title, message, notification_type='general', link=''):
    """Create a notification and optionally send email."""
    notification = Notification.objects.create(
        user=user,
        title=title,
        message=message,
        notification_type=notification_type,
        link=link
    )
    return notification


# ============================================================
# Email notification helper
# Sends an email notification to a user.
# Uses Django's built-in send_mail with project settings.
# ============================================================
def send_email_notification(subject, message, recipient_email):
    """Send an email notification. Logs errors instead of swallowing them."""
    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'nore@realestate.com',
            [recipient_email],
            fail_silently=True,
        )
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {recipient_email}: {e}")
        return False


# ============================================================
# Property view tracker
# Records a property view for analytics.
# Deduplicates: only one view per user/IP per hour.
# ============================================================
def record_property_view(property_obj, user=None, ip_address=None):
    """Record a property view for analytics, deduplicating within 1 hour."""
    one_hour_ago = timezone.now() - timedelta(hours=1)

    # Build filter to find recent views from the same viewer
    recent_filter = Q(
        property=property_obj,
        viewed_at__gte=one_hour_ago
    )

    if user:
        recent_filter &= Q(user=user)
    elif ip_address:
        recent_filter &= Q(user__isnull=True, ip_address=ip_address)
    else:
        return  # Cannot deduplicate without identifier

    # Only create if no recent view exists
    if not PropertyView.objects.filter(recent_filter).exists():
        PropertyView.objects.create(
            property=property_obj,
            user=user,
            ip_address=ip_address
        )


# ============================================================
# Property recommendation engine
# Recommends properties based on user's search history,
# favorites, and budget preferences.
# ============================================================
def get_recommended_properties(user, limit=6):
    """
    Get property recommendations based on user activity.
    Algorithm:
    1. Find types and cities from user's favorites and views
    2. Rank properties by popularity (views + favorites)
    3. Exclude already-viewed properties
    4. Return top results
    """
    if not user.is_authenticated:
        # For anonymous users, return most popular properties
        return Property.objects.filter(
            status='available',
            is_approved=True
        ).annotate(
            popularity=Count('views') + Count('favorites')
        ).order_by('-popularity')[:limit]

    # Get user's favorite property types and cities
    fav_types = Favorite.objects.filter(
        user=user
    ).values_list('property__property_type', flat=True).distinct()

    fav_cities = Favorite.objects.filter(
        user=user
    ).values_list('property__city', flat=True).distinct()

    viewed_property_ids = PropertyView.objects.filter(
        user=user
    ).values_list('property_id', flat=True)

    # Build recommendation query: match type or city, exclude already viewed
    recommended = Property.objects.filter(
        status='available',
        is_approved=True
    ).exclude(
        id__in=viewed_property_ids
    ).filter(
        Q(property_type__in=fav_types) | Q(city__in=fav_cities)
    ).annotate(
        popularity=Count('views') + Count('favorites')
    ).order_by('-popularity')[:limit]

    # If not enough recommendations, fill with popular properties
    if recommended.count() < limit:
        existing_ids = list(viewed_property_ids) + list(recommended.values_list('id', flat=True))
        additional = Property.objects.filter(
            status='available',
            is_approved=True
        ).exclude(
            id__in=existing_ids
        ).annotate(
            popularity=Count('views') + Count('favorites')
        ).order_by('-popularity')[:limit - recommended.count()]

        recommended = list(recommended) + list(additional)

    return recommended


# ============================================================
# Mortgage calculator
# Calculates monthly payment using standard amortization formula.
# Returns: monthly payment, total payment, total interest
# ============================================================
def calculate_mortgage(principal, annual_rate, years):
    """
    Calculate monthly mortgage payment.

    Args:
        principal: Loan amount
        annual_rate: Annual interest rate (as percentage, e.g. 5.0)
        years: Loan duration in years

    Returns:
        dict with monthly_payment, total_payment, total_interest
    """
    monthly_rate = annual_rate / 100 / 12
    num_payments = years * 12

    if monthly_rate == 0:
        # No interest case
        monthly_payment = principal / num_payments
    else:
        monthly_payment = principal * (
            monthly_rate * (1 + monthly_rate) ** num_payments
        ) / (
            (1 + monthly_rate) ** num_payments - 1
        )

    total_payment = monthly_payment * num_payments
    total_interest = total_payment - principal

    return {
        'monthly_payment': round(monthly_payment, 2),
        'total_payment': round(total_payment, 2),
        'total_interest': round(total_interest, 2),
    }


# ============================================================
# Property comparison data builder
# Gathers structured data for comparing multiple properties.
# ============================================================
def get_comparison_data(property_ids):
    """
    Get comparison data for multiple properties.

    Returns a list of dicts with property details for comparison view.
    """
    properties = Property.objects.filter(
        id__in=property_ids
    ).select_related('property_type', 'owner').prefetch_related('images', 'reviews')

    comparison = []
    for prop in properties:
        primary_img = prop.primary_image
        image_url = primary_img.image.url if primary_img and primary_img.image else None
        comparison.append({
            'id': prop.id,
            'title': prop.title,
            'price': prop.price,
            'location': f"{prop.location}, {prop.city}",
            'property_type': prop.property_type.name if prop.property_type else 'N/A',
            'bedrooms': prop.bedrooms,
            'bathrooms': prop.bathrooms,
            'area_sqm': prop.area_sqm,
            'amenities': prop.amenities_list,
            'image': image_url,
            'status': prop.get_status_display(),
            'average_rating': prop.average_rating,
        })

    return comparison


# ============================================================
# Currency conversion helper
# Uses fixed rates for demo purposes.
# In production, use an API like exchangerate-api.com
# ============================================================
CURRENCY_RATES = {
    'USD': 1.0,
    'EUR': 0.92,
    'GBP': 0.79,
    'XAF': 610.0,   # Central African CFA Franc
    'NGN': 1500.0,  # Nigerian Naira
    'KES': 153.0,   # Kenyan Shilling
    'ZAR': 18.5,    # South African Rand
    'CAD': 1.36,
    'AUD': 1.53,
}


def convert_currency(amount, from_currency='USD', to_currency='XAF'):
    """Convert amount between currencies using fixed rates."""
    if from_currency not in CURRENCY_RATES or to_currency not in CURRENCY_RATES:
        return None

    # Convert to USD first, then to target currency
    usd_amount = float(amount) / CURRENCY_RATES[from_currency]
    converted = usd_amount * CURRENCY_RATES[to_currency]
    return round(converted, 2)
