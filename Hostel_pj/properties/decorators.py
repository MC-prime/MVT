# properties/decorators.py
"""
View decorators for role-based access control.
Restricts access to views based on the user's profile role.
"""

from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


# ============================================================
# Role-based access decorator
# Usage: @role_required('agent') or @role_required('buyer', 'agent')
# Checks if the logged-in user has one of the required roles.
# ============================================================
def role_required(*roles):
    """
    Decorator that checks if the user has one of the specified roles.
    Redirects to home with an error message if access is denied.
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, "Please log in to access this page.")
                return redirect('properties:login')

            user_role = request.user.profile.role
            if user_role not in roles:
                messages.error(
                    request,
                    "You don't have permission to access this page."
                )
                return redirect('properties:home')

            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


# ============================================================
# Agent-only decorator (shorthand for role_required('agent'))
# ============================================================
def agent_required(view_func):
    """Restricts view access to users with agent role only."""
    return role_required('agent')(view_func)


# ============================================================
# Admin-only decorator (shorthand for role_required('admin'))
# ============================================================
def admin_required(view_func):
    """Restricts view access to admin users only."""
    return role_required('admin')(view_func)
