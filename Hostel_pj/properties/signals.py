# properties/signals.py
"""
Signal handlers for the properties app.
Automatically creates a Profile when a new User is registered.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Profile


# ============================================================
# Auto-create Profile on User registration
# When a new User is created, a matching Profile is
# automatically created with default buyer role.
# ============================================================
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Create a profile when a new user is created."""
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Save profile when user is saved (if profile exists)."""
    # Only save if profile exists — prevents race condition
    # where this signal fires before create_user_profile
    if hasattr(instance, 'profile'):
        instance.profile.save()
