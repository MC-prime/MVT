# properties/signals.py
"""
Signals — automatically create a UserProfile whenever a new User
is registered via Django's auth system.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import UserProfile


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Create a UserProfile immediately after User creation."""
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Persist profile changes when the User is saved.
    Uses hasattr guard to prevent crash if signal fires
    before create_user_profile (race condition safety).
    """
    if hasattr(instance, 'userprofile'):
        instance.userprofile.save()
