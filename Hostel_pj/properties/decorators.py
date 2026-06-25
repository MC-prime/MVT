# properties/decorators.py
"""
Custom decorators for role-based access control.
Usage:
    @role_required('agent')          — single role
    @role_required('buyer', 'agent') — multiple roles
    @agent_required                  — shorthand for role_required('agent')
    @admin_required                  — shorthand for role_required('admin')
"""

from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def role_required(*roles):
    """Restrict view access to users whose profile role is in `roles`."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, "Please log in to continue.")
                return redirect('properties:login')
            # Suspended users cannot access anything
            if not request.user.is_active:
                messages.error(request, "Your account has been suspended.")
                return redirect('properties:login')
            if request.user.profile.role not in roles:
                messages.error(request, "You don't have permission for this page.")
                return redirect('properties:home')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def agent_required(view_func):
    """Shorthand — only agents/owners may access."""
    return role_required('agent')(view_func)


def admin_required(view_func):
    """Shorthand — only admins may access."""
    return role_required('admin')(view_func)


def buyer_required(view_func):
    """Shorthand — only buyers/tenants may access."""
    return role_required('buyer')(view_func)
