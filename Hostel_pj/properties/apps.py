# properties/apps.py
"""
App configuration for the properties application.
Registers signal handlers for automatic profile creation.
"""

from django.apps import AppConfig


class PropertiesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'properties'
    verbose_name = 'Real Estate Properties'

    def ready(self):
        """Import signals when the app is ready."""
        import properties.signals
