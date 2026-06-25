# properties/templatetags/property_tags.py
"""
Custom template filters for formatting data in templates.
"""

from django import template
register = template.Library()


@register.filter(name='currency')
def currency(value):
    """Format a number with commas: 150000 → '150,000'."""
    try:
        return f"{int(value):,}"
    except (ValueError, TypeError):
        return value


@register.filter(name='star_rating')
def star_rating(value):
    """Convert int 1-5 into filled/empty stars: ★★★☆☆"""
    try:
        v = int(value)
        return "★" * v + "☆" * (5 - v)
    except (ValueError, TypeError):
        return "☆☆☆☆☆"
