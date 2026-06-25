# properties/apps.py
"""App configuration — registers signal handlers on startup."""

from django.apps import AppConfig


class PropertiesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'properties'
    verbose_name = 'Real Estate'

    def ready(self):
        # Import signals so post_save hooks are registered
        import properties.signals  # noqa: F401
