# properties/context_processors.py
"""
Template context processors — inject global data into every template
without needing to pass it from every view.
"""

from .models import Notification, Message


def global_context(request):
    """Add unread notification and message counts to every page."""
    ctx = {'unread_notifications': 0, 'unread_messages': 0}
    if request.user.is_authenticated:
        ctx['unread_notifications'] = Notification.objects.filter(user=request.user, is_read=False).count()
        ctx['unread_messages'] = Message.objects.filter(receiver=request.user, is_read=False).count()
    return ctx
