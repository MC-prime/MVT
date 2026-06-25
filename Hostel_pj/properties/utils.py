# properties/utils.py
"""
Utility / helper functions shared across views.
Includes: notifications, view tracking, recommendations,
mortgage math, currency conversion, lease text generation.
"""

import logging
from datetime import timedelta
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Count, Q
from django.utils import timezone
from .models import Notification, Property, PropertyView, Favorite

logger = logging.getLogger(__name__)


# ============================================================
# NOTIFICATION HELPER
# Creates a Notification record.  Optionally sends an email.
# ============================================================
def create_notification(user, title, message, notification_type='general', link=''):
    return Notification.objects.create(
        user=user, title=title, message=message,
        notification_type=notification_type, link=link,
    )


def send_email_notification(subject, message, recipient_email):
    """Send email; log errors instead of swallowing them silently."""
    try:
        send_mail(subject, message, getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@realestate.com'),
                  [recipient_email], fail_silently=True)
        return True
    except Exception as e:
        logger.error(f"Email to {recipient_email} failed: {e}")
        return False


# ============================================================
# VIEW TRACKING (with deduplication)
# One record per user/IP per hour to keep analytics sane.
# ============================================================
def record_property_view(property_obj, user=None, ip_address=None):
    one_hour_ago = timezone.now() - timedelta(hours=1)
    recent = Q(property=property_obj, viewed_at__gte=one_hour_ago)
    if user:
        recent &= Q(user=user)
    elif ip_address:
        recent &= Q(user__isnull=True, ip_address=ip_address)
    else:
        return  # can't deduplicate without an identifier
    if not PropertyView.objects.filter(recent).exists():
        PropertyView.objects.create(property=property_obj, user=user, ip_address=ip_address)


# ============================================================
# RECOMMENDATION ENGINE
# Suggests properties based on the user's favorites and views.
# ============================================================
def get_recommended_properties(user, limit=6):
    if not user.is_authenticated:
        return Property.objects.filter(status='available', is_approved=True) \
            .annotate(pop=Count('views') + Count('favorites')).order_by('-pop')[:limit]

    fav_types = Favorite.objects.filter(user=user).values_list('property__property_type', flat=True).distinct()
    fav_cities = Favorite.objects.filter(user=user).values_list('property__city', flat=True).distinct()
    seen_ids = PropertyView.objects.filter(user=user).values_list('property_id', flat=True)

    recs = Property.objects.filter(status='available', is_approved=True) \
        .exclude(id__in=seen_ids) \
        .filter(Q(property_type__in=fav_types) | Q(city__in=fav_cities)) \
        .annotate(pop=Count('views') + Count('favorites')).order_by('-pop')[:limit]

    if recs.count() < limit:
        extra = Property.objects.filter(status='available', is_approved=True) \
            .exclude(id__in=list(seen_ids) + list(recs.values_list('id', flat=True))) \
            .annotate(pop=Count('views') + Count('favorites')).order_by('-pop')[:limit - recs.count()]
        return list(recs) + list(extra)
    return recs


# ============================================================
# MORTGAGE CALCULATOR
# Standard amortization formula.
# ============================================================
def calculate_mortgage(principal, annual_rate, years):
    monthly_rate = annual_rate / 100 / 12
    n = years * 12
    if monthly_rate == 0:
        monthly = principal / n
    else:
        monthly = principal * (monthly_rate * (1 + monthly_rate) ** n) / ((1 + monthly_rate) ** n - 1)
    return {
        'monthly_payment': round(monthly, 2),
        'total_payment': round(monthly * n, 2),
        'total_interest': round(monthly * n - principal, 2),
    }


# ============================================================
# PROPERTY COMPARISON DATA BUILDER
# ============================================================
def get_comparison_data(property_ids):
    from .models import Property
    props = Property.objects.filter(id__in=property_ids) \
        .select_related('property_type', 'owner').prefetch_related('images', 'reviews')
    data = []
    for p in props:
        img = p.primary_image
        data.append({
            'id': p.id, 'title': p.title, 'price': p.price,
            'location': f"{p.location}, {p.city}",
            'property_type': p.property_type.name if p.property_type else 'N/A',
            'bedrooms': p.bedrooms, 'bathrooms': p.bathrooms,
            'area_sqm': p.area_sqm, 'amenities': p.amenities_list,
            'image': img.image.url if img and img.image else None,
            'status': p.get_status_display(),
            'average_rating': p.average_rating,
        })
    return data


# ============================================================
# CURRENCY CONVERSION (fixed rates for demo)
# ============================================================
CURRENCY_RATES = {
    'USD': 1.0, 'EUR': 0.92, 'GBP': 0.79, 'XAF': 610.0,
    'NGN': 1500.0, 'KES': 153.0, 'ZAR': 18.5, 'CAD': 1.36, 'AUD': 1.53,
}


def convert_currency(amount, from_currency='USD', to_currency='XAF'):
    if from_currency not in CURRENCY_RATES or to_currency not in CURRENCY_RATES:
        return None
    usd = float(amount) / CURRENCY_RATES[from_currency]
    return round(usd * CURRENCY_RATES[to_currency], 2)


# ============================================================
# LEASE TEXT GENERATOR
# Returns a plain-text lease agreement (swap for PDF in prod).
# ============================================================
def generate_lease_text(property_obj, tenant_name):
    return (
        f"LEASE AGREEMENT\n{'=' * 40}\n\n"
        f"Property: {property_obj.title}\n"
        f"Location: {property_obj.location}, {property_obj.city}\n"
        f"Area: {property_obj.area_sqm} m²\n"
        f"Bedrooms: {property_obj.bedrooms} | Bathrooms: {property_obj.bathrooms}\n\n"
        f"Owner: {property_obj.owner.get_full_name() or property_obj.owner.username}\n"
        f"Tenant: {tenant_name}\n"
        f"Date: {timezone.now().strftime('%B %d, %Y')}\n\n"
        f"Monthly Rent: {property_obj.price:,.2f} FCFA\n"
        f"Lease Duration: 12 months\n\n"
        f"Terms and conditions apply.\n\n"
        f"Owner signature: ___________________\n"
        f"Tenant signature: ___________________\n"
    )
