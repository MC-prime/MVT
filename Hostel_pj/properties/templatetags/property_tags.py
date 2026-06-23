# properties/templatetags/property_tags.py
"""
Custom template tags and filters for the properties app.
Provides reusable template logic for currency formatting,
property status badges, and star ratings.
"""

from django import template

register = template.Library()


# ============================================================
# Currency formatting filter
# Converts a number into a formatted currency string (e.g. 150000 -> "150,000")
# Usage: {{ property.price|currency }}
# ============================================================
@register.filter(name='currency')
def currency(value):
    try:
        return f"{int(value):,}"
    except (ValueError, TypeError):
        return value


# ============================================================
# Star rating filter
# Converts an integer rating (1-5) into a string of filled/empty star characters
# Usage: {{ review.rating|star_rating }}
# ============================================================
@register.filter(name='star_rating')
def star_rating(value):
    try:
        value = int(value)
        return "★" * value + "☆" * (5 - value)
    except (ValueError, TypeError):
        return "☆☆☆☆☆"


# ============================================================
# Percentage filter
# Calculates and formats a percentage value
# Usage: {{ value|percentage:total }}
# ============================================================
@register.filter(name='percentage')
def percentage(value, total):
    try:
        total = int(total)
        if total == 0:
            return "0%"
        return f"{(int(value) / total) * 100:.1f}%"
    except (ValueError, TypeError, ZeroDivisionError):
        return "0%"
