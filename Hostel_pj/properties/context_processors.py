# properties/context_processors.py
"""
Template context processors for the properties app.
Makes global data available to all templates automatically.
"""

from django.contrib.auth.models import User
from .models import Notification, Message


# ============================================================
# Global context processor
# Adds notification count, unread messages count, and
# available roles to every template context.
# ============================================================
def global_context(request):
    """Add global context variables available in all templates."""
    context = {
        'unread_notifications': 0,
        'unread_messages': 0,
    }

    if request.user.is_authenticated:
        # Count unread notifications for the navbar badge
        context['unread_notifications'] = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()

        # Count unread messages for the navbar badge
        context['unread_messages'] = Message.objects.filter(
            receiver=request.user,
            is_read=False
        ).count()

    return context
