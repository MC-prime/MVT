# properties/views.py
"""
Views for the properties app.
Contains all view logic for: authentication, property CRUD,
search/filter, dashboard, messaging, appointments, reviews,
favorites, comparison, mortgage calculator, and more.

Each view section is separated by a comment block for clarity.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q, Count, Avg
from django.db.models.functions import TruncDate
from django.http import JsonResponse, HttpResponse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import datetime, timedelta

from .models import (
    Profile, Property, PropertyImage, PropertyType,
    Favorite, Appointment, Review, Message,
    Notification, PropertyView, Document
)
from .forms import (
    UserRegistrationForm, LoginForm, ProfileForm,
    UserUpdateForm, PropertyForm, PropertyImageFormSet,
    PropertySearchForm, ReviewForm, AppointmentForm,
    MessageForm, DocumentForm, MortgageCalculatorForm,
    PasswordResetRequestForm
)
from .decorators import role_required, agent_required, admin_required
from .utils import (
    create_notification, record_property_view,
    get_recommended_properties, calculate_mortgage,
    get_comparison_data, convert_currency
)


# ============================================================
# AUTHENTICATION VIEWS
# Handle user registration, login, logout, and profile management.
# ============================================================

# ------------------------------------------------------------
# USER REGISTRATION
# Creates a new user account and associated profile.
# Automatically logs in the user after successful registration.
# ------------------------------------------------------------
def register_view(request):
    """Register a new user account."""
    if request.user.is_authenticated:
        return redirect('properties:home')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            # Save the new user
            user = form.save()

            # Set the role on the auto-created profile
            profile = user.profile
            profile.role = form.cleaned_data['role']
            if form.cleaned_data.get('phone'):
                profile.phone = form.cleaned_data['phone']
            profile.save()

            # Log the user in immediately after registration
            login(request, user)
            messages.success(request, f"Welcome {user.first_name}! Your account has been created.")
            return redirect('properties:home')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = UserRegistrationForm()

    return render(request, 'properties/register.html', {'form': form})


# ------------------------------------------------------------
# USER LOGIN
# Authenticates user credentials and redirects to dashboard.
# Supports both username and email login.
# ------------------------------------------------------------
def login_view(request):
    """Log in an existing user."""
    if request.user.is_authenticated:
        return redirect('properties:home')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']

            # Try to authenticate by username first
            user = authenticate(request, username=username, password=password)

            # If username auth fails, try email lookup
            if not user:
                try:
                    user_obj = User.objects.get(email=username)
                    user = authenticate(
                        request,
                        username=user_obj.username,
                        password=password
                    )
                except User.DoesNotExist:
                    pass

            if user:
                login(request, user)
                messages.success(request, f"Welcome back, {user.first_name or user.username}!")
                # Redirect to 'next' URL if provided, else home (validate to prevent open redirect)
                next_url = request.GET.get('next', 'properties:home')
                if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                    return redirect(next_url)
                return redirect('properties:home')
            else:
                messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm()

    return render(request, 'properties/login.html', {'form': form})


# ------------------------------------------------------------
# USER LOGOUT
# Logs out the current user and redirects to home.
# ------------------------------------------------------------
@login_required
@require_POST
def logout_view(request):
    """Log out the current user."""
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('properties:home')


# ------------------------------------------------------------
# USER PROFILE VIEW
# Displays the user's profile information.
# Shows property listings if user is an agent.
# ------------------------------------------------------------
@login_required
def profile_view(request):
    """Display user profile page."""
    user = request.user
    profile = user.profile

    # Get agent-specific data if applicable
    agent_properties = []
    if profile.is_agent:
        agent_properties = Property.objects.filter(owner=user)[:5]

    # Get user's favorites
    favorites = Favorite.objects.filter(user=user).select_related('property')[:5]

    context = {
        'profile': profile,
        'agent_properties': agent_properties,
        'favorites': favorites,
    }
    return render(request, 'properties/profile.html', context)


# ------------------------------------------------------------
# EDIT PROFILE
# Allows users to update their account and profile information.
# Handles both User model and Profile model updates.
# ------------------------------------------------------------
@login_required
def edit_profile_view(request):
    """Edit user profile and account details."""
    user = request.user
    profile = user.profile

    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=user)
        profile_form = ProfileForm(
            request.POST, request.FILES, instance=profile
        )

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect('properties:profile')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        user_form = UserUpdateForm(instance=user)
        profile_form = ProfileForm(instance=profile)

    context = {
        'user_form': user_form,
        'profile_form': profile_form,
    }
    return render(request, 'properties/edit_profile.html', context)


# ------------------------------------------------------------
# PASSWORD RESET REQUEST
# Sends a password reset email to the user.
# ------------------------------------------------------------
def password_reset_view(request):
    """Request a password reset via email."""
    if request.method == 'POST':
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
                # In production, send actual reset email
                messages.success(
                    request,
                    "If an account exists with that email, "
                    "you'll receive a password reset link."
                )
            except User.DoesNotExist:
                # Same message for security (don't reveal if email exists)
                messages.success(
                    request,
                    "If an account exists with that email, "
                    "you'll receive a password reset link."
                )
            return redirect('properties:login')
    else:
        form = PasswordResetRequestForm()

    return render(request, 'properties/password_reset.html', {'form': form})


# ============================================================
# PROPERTY LISTING VIEWS
# Handle browsing, searching, creating, editing, and
# deleting property listings.
# ============================================================

# ------------------------------------------------------------
# HOME PAGE
# Displays featured properties, search form, and categories.
# Shows recommended properties for logged-in users.
# ------------------------------------------------------------
def home_view(request):
    """Home page with featured properties and search."""
    # Get approved properties for display
    featured_properties = Property.objects.filter(
        status='available',
        is_approved=True
    ).select_related('property_type', 'owner').prefetch_related('images')[:6]

    # Get property types for category browsing
    property_types = PropertyType.objects.annotate(
        property_count=Count('properties', filter=Q(properties__is_approved=True))
    )

    # Get recommended properties for logged-in users
    recommended = []
    if request.user.is_authenticated:
        recommended = get_recommended_properties(request.user, limit=4)

    context = {
        'featured_properties': featured_properties,
        'property_types': property_types,
        'recommended': recommended,
        'search_form': PropertySearchForm(),
    }
    return render(request, 'properties/home.html', context)


# ------------------------------------------------------------
# PROPERTY LIST / SEARCH PAGE
# Full property listing with search, filtering, and pagination.
# Supports filtering by location, price, type, bedrooms, status.
# ------------------------------------------------------------
def property_list_view(request):
    """Display all approved properties with search and filters."""
    properties = Property.objects.filter(
        is_approved=True
    ).select_related(
        'property_type', 'owner'
    ).prefetch_related('images', 'reviews')

    # Initialize search form with submitted data
    search_form = PropertySearchForm(request.GET)

    if search_form.is_valid():
        # Text search across multiple fields
        query = search_form.cleaned_data.get('query')
        if query:
            properties = properties.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(location__icontains=query) |
                Q(city__icontains=query)
            )

        # Location filter
        location = search_form.cleaned_data.get('location')
        if location:
            properties = properties.filter(
                Q(city__icontains=location) |
                Q(location__icontains=location)
            )

        # Property type filter
        property_type = search_form.cleaned_data.get('property_type')
        if property_type:
            properties = properties.filter(property_type=property_type)

        # Price range filter
        min_price = search_form.cleaned_data.get('min_price')
        if min_price is not None:
            properties = properties.filter(price__gte=min_price)

        max_price = search_form.cleaned_data.get('max_price')
        if max_price is not None:
            properties = properties.filter(price__lte=max_price)

        # Bedrooms filter
        bedrooms = search_form.cleaned_data.get('bedrooms')
        if bedrooms is not None:
            properties = properties.filter(bedrooms__gte=bedrooms)

        # Status filter
        status = search_form.cleaned_data.get('status')
        if status:
            properties = properties.filter(status=status)

        # Buy/Rent filter
        is_for_rent = search_form.cleaned_data.get('is_for_rent')
        if is_for_rent is not None:
            properties = properties.filter(is_for_rent=is_for_rent)

    # Pagination: 12 properties per page
    paginator = Paginator(properties, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'search_form': search_form,
        'total_results': paginator.count,
    }
    return render(request, 'properties/property_list.html', context)


# ------------------------------------------------------------
# PROPERTY DETAIL PAGE
# Shows full property details, image gallery, reviews,
# similar properties, and map location.
# Records a view for analytics.
# ------------------------------------------------------------
def property_detail_view(request, pk):
    """Display detailed property information."""
    property_obj = get_object_or_404(
        Property.objects.select_related(
            'property_type', 'owner', 'owner__profile'
        ).prefetch_related('images', 'reviews', 'documents'),
        pk=pk,
        is_approved=True
    )

    # Record this view for analytics
    record_property_view(
        property_obj,
        user=request.user if request.user.is_authenticated else None,
        ip_address=get_client_ip(request)
    )

    # Get all images for gallery
    images = property_obj.images.all()

    # Get reviews with user info
    reviews = property_obj.reviews.select_related('user').all()
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0

    # Check if current user has favorited this property
    is_favorited = False
    if request.user.is_authenticated:
        is_favorited = Favorite.objects.filter(
            user=request.user,
            property=property_obj
        ).exists()

    # Get similar properties (same type, different listing)
    similar_properties = Property.objects.filter(
        property_type=property_obj.property_type,
        is_approved=True,
        status='available'
    ).exclude(pk=property_obj.pk).select_related('property_type').prefetch_related('images')[:3]

    # Get documents for this property
    documents = property_obj.documents.all()

    context = {
        'property': property_obj,
        'images': images,
        'reviews': reviews,
        'avg_rating': round(avg_rating, 1),
        'review_count': reviews.count(),
        'is_favorited': is_favorited,
        'similar_properties': similar_properties,
        'documents': documents,
    }
    return render(request, 'properties/property_detail.html', context)


# ------------------------------------------------------------
# CREATE PROPERTY LISTING
# Agent/Owner form to create a new property listing.
# New listings require admin approval before going public.
# ------------------------------------------------------------
@login_required
@agent_required
def property_create_view(request):
    """Create a new property listing (agents/owners only)."""

    if request.method == 'POST':
        form = PropertyForm(request.POST)
        image_formset = PropertyImageFormSet(
            request.POST, request.FILES,
            prefix='images'
        )

        if form.is_valid() and image_formset.is_valid():
            # Save property with current user as owner
            property_obj = form.save(commit=False)
            property_obj.owner = request.user

            # Save amenities from comma-separated input
            property_obj.amenities = form.cleaned_data.get('amenities_input', '')
            property_obj.save()

            # Save the image formset (attaches images to the property)
            image_formset.instance = property_obj
            image_formset.save()

            messages.success(
                request,
                "Property listing created! It will be visible "
                "after admin approval."
            )
            return redirect('properties:property_detail', pk=property_obj.pk)
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = PropertyForm()
        image_formset = PropertyImageFormSet(prefix='images')

    context = {
        'form': form,
        'image_formset': image_formset,
        'action': 'Create',
    }
    return render(request, 'properties/property_form.html', context)


# ------------------------------------------------------------
# EDIT PROPERTY LISTING
# Allows the owner to update their property listing details
# and manage uploaded images.
# ------------------------------------------------------------
@login_required
def property_edit_view(request, pk):
    """Edit an existing property listing (owner only)."""
    property_obj = get_object_or_404(Property, pk=pk)

    # Only the owner can edit their listing
    if property_obj.owner != request.user:
        messages.error(request, "You can only edit your own listings.")
        return redirect('properties:property_detail', pk=pk)

    if request.method == 'POST':
        form = PropertyForm(request.POST, instance=property_obj)
        image_formset = PropertyImageFormSet(
            request.POST, request.FILES,
            instance=property_obj,
            prefix='images'
        )

        if form.is_valid() and image_formset.is_valid():
            property_obj = form.save(commit=False)
            property_obj.amenities = form.cleaned_data.get('amenities_input', '')
            property_obj.save()
            image_formset.save()

            messages.success(request, "Property listing updated!")
            return redirect('properties:property_detail', pk=property_obj.pk)
    else:
        form = PropertyForm(instance=property_obj)
        image_formset = PropertyImageFormSet(
            instance=property_obj, prefix='images'
        )

    context = {
        'form': form,
        'image_formset': image_formset,
        'property': property_obj,
        'action': 'Edit',
    }
    return render(request, 'properties/property_form.html', context)


# ------------------------------------------------------------
# DELETE PROPERTY LISTING
# Allows the owner or admin to delete a property listing.
# ------------------------------------------------------------
@login_required
def property_delete_view(request, pk):
    """Delete a property listing (owner or admin only)."""
    property_obj = get_object_or_404(Property, pk=pk)

    # Check permission: owner or admin
    if property_obj.owner != request.user and not request.user.profile.is_admin_user:
        messages.error(request, "You don't have permission to delete this listing.")
        return redirect('properties:property_detail', pk=pk)

    if request.method == 'POST':
        property_obj.delete()
        messages.success(request, "Property listing deleted.")
        return redirect('properties:property_list')

    return render(request, 'properties/property_confirm_delete.html', {
        'property': property_obj
    })


# ------------------------------------------------------------
# AGENT DASHBOARD
# Shows agent's listings, inquiries, appointments, and analytics.
# ------------------------------------------------------------
@login_required
@agent_required
def agent_dashboard_view(request):
    """Dashboard for agents to manage their listings and inquiries."""

    user = request.user

    # Get agent's listings with statistics
    my_properties = Property.objects.filter(owner=user).annotate(
        view_count=Count('views'),
        favorite_count=Count('favorites'),
        inquiry_count=Count('messages'),
    )

    # Get pending appointments
    pending_appointments = Appointment.objects.filter(
        property__owner=user,
        status='pending'
    ).select_related('user', 'property')[:10]

    # Get recent messages
    recent_messages = Message.objects.filter(
        Q(sender=user) | Q(receiver=user)
    ).select_related('sender', 'receiver', 'property')[:10]

    # Calculate agent statistics
    total_views = sum(p.view_count for p in my_properties)
    total_favorites = sum(p.favorite_count for p in my_properties)
    total_inquiries = sum(p.inquiry_count for p in my_properties)

    context = {
        'my_properties': my_properties,
        'pending_appointments': pending_appointments,
        'recent_messages': recent_messages,
        'total_views': total_views,
        'total_favorites': total_favorites,
        'total_inquiries': total_inquiries,
    }
    return render(request, 'properties/agent_dashboard.html', context)


# ------------------------------------------------------------
# ADMIN DASHBOARD
# Admin panel showing all users, pending approvals, and reports.
# ------------------------------------------------------------
@login_required
@admin_required
def admin_dashboard_view(request):
    """Dashboard for administrators."""

    # Get pending approval listings
    pending_listings = Property.objects.filter(
        is_approved=False
    ).select_related('owner', 'property_type')[:20]

    # Get platform statistics
    stats = {
        'total_users': User.objects.count(),
        'total_agents': Profile.objects.filter(role='agent').count(),
        'total_properties': Property.objects.count(),
        'approved_properties': Property.objects.filter(is_approved=True).count(),
        'pending_properties': pending_listings.count(),
        'total_appointments': Appointment.objects.count(),
        'total_messages': Message.objects.count(),
    }

    # Recent user registrations
    recent_users = User.objects.select_related('profile').order_by('-date_joined')[:10]

    context = {
        'pending_listings': pending_listings,
        'stats': stats,
        'recent_users': recent_users,
    }
    return render(request, 'properties/admin_dashboard.html', context)


# ------------------------------------------------------------
# ADMIN: APPROVE/REJECT LISTING
# Toggle approval status for a property listing.
# ------------------------------------------------------------
@login_required
@admin_required
@require_POST
def approve_listing_view(request, pk):
    """Approve a property listing (admin only)."""
    property_obj = get_object_or_404(Property, pk=pk)
    property_obj.is_approved = True
    property_obj.save()

    # Notify the property owner
    create_notification(
        user=property_obj.owner,
        title="Listing Approved",
        message=f"Your listing '{property_obj.title}' has been approved and is now live.",
        notification_type='listing_approved',
        link=f'/properties/{property_obj.pk}/'
    )

    messages.success(request, f"'{property_obj.title}' has been approved.")
    return redirect('properties:admin_dashboard')


@login_required
@admin_required
@require_POST
def reject_listing_view(request, pk):
    """Reject/unpublish a property listing (admin only)."""
    property_obj = get_object_or_404(Property, pk=pk)
    property_obj.is_approved = False
    property_obj.save()

    # Notify the property owner
    create_notification(
        user=property_obj.owner,
        title="Listing Rejected",
        message=f"Your listing '{property_obj.title}' was not approved. Please review and update.",
        notification_type='listing_rejected'
    )

    messages.warning(request, f"'{property_obj.title}' has been rejected.")
    return redirect('properties:admin_dashboard')


# ============================================================
# FAVORITES / WISHLIST VIEWS
# Allow users to save and manage their favorite properties.
# ============================================================

# ------------------------------------------------------------
# TOGGLE FAVORITE
# Adds or removes a property from the user's favorites.
# Returns JSON for AJAX requests, redirects for standard requests.
# ------------------------------------------------------------
@login_required
@require_POST
def toggle_favorite_view(request, pk):
    """Add or remove a property from favorites (toggle)."""
    property_obj = get_object_or_404(Property, pk=pk)
    favorite, created = Favorite.objects.get_or_create(
        user=request.user,
        property=property_obj
    )

    if not created:
        # Already favorited, so remove it
        favorite.delete()
        is_favorited = False
    else:
        is_favorited = True

    # Return JSON for AJAX/fetch requests
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'is_favorited': is_favorited,
            'favorite_count': property_obj.favorite_count
        })

    return redirect('properties:property_detail', pk=pk)


# ------------------------------------------------------------
# FAVORITES LIST
# Displays all properties the user has saved.
# ------------------------------------------------------------
@login_required
def favorites_view(request):
    """Display user's saved/favorite properties."""
    favorites = Favorite.objects.filter(
        user=request.user
    ).select_related(
        'property', 'property__property_type'
    ).prefetch_related('property__images')

    context = {
        'favorites': favorites,
    }
    return render(request, 'properties/favorites.html', context)


# ============================================================
# PROPERTY COMPARISON VIEW
# Allows users to compare multiple properties side-by-side.
# ============================================================

# ------------------------------------------------------------
# COMPARE PROPERTIES
# Takes property IDs from query parameters and displays
# a comparison table of selected properties.
# ------------------------------------------------------------
@login_required
def compare_view(request):
    """Compare multiple properties side-by-side."""
    # Get property IDs from query string: ?ids=uuid1,uuid2,uuid3
    ids_param = request.GET.get('ids', '')
    if ids_param:
        property_ids = [pid.strip() for pid in ids_param.split(',') if pid.strip()]
    else:
        property_ids = []

    comparison_data = []
    if property_ids:
        comparison_data = get_comparison_data(property_ids)

    context = {
        'comparison_data': comparison_data,
        'property_ids': ids_param,
    }
    return render(request, 'properties/compare.html', context)


# ============================================================
# REVIEW VIEWS
# Allow users to leave reviews and ratings on properties.
# ============================================================

# ------------------------------------------------------------
# ADD REVIEW
# Submit a review for a property. One review per user per property.
# ------------------------------------------------------------
@login_required
def add_review_view(request, pk):
    """Add a review to a property."""
    property_obj = get_object_or_404(Property, pk=pk)

    # Check if user already reviewed this property
    existing_review = Review.objects.filter(
        user=request.user,
        property=property_obj
    ).first()

    if existing_review:
        messages.warning(request, "You've already reviewed this property.")
        return redirect('properties:property_detail', pk=pk)

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.property = property_obj
            review.rating = int(form.cleaned_data['rating'])
            review.save()

            # Notify the property owner
            create_notification(
                user=property_obj.owner,
                title="New Review",
                message=f"{request.user.username} left a {review.rating}-star review on '{property_obj.title}'.",
                notification_type='review',
                link=f'/properties/{property_obj.pk}/'
            )

            messages.success(request, "Your review has been submitted!")
            return redirect('properties:property_detail', pk=pk)
    else:
        form = ReviewForm()

    context = {
        'form': form,
        'property': property_obj,
    }
    return render(request, 'properties/add_review.html', context)


# ============================================================
# APPOINTMENT / VISIT BOOKING VIEWS
# Allow users to schedule property visits with agents.
# ============================================================

# ------------------------------------------------------------
# BOOK APPOINTMENT
# Create a new visit appointment request for a property.
# ------------------------------------------------------------
@login_required
def book_appointment_view(request, pk):
    """Book a property visit appointment."""
    property_obj = get_object_or_404(Property, pk=pk)

    # Cannot book a visit to your own property
    if property_obj.owner == request.user:
        messages.warning(request, "You cannot book a visit for your own property.")
        return redirect('properties:property_detail', pk=pk)

    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.user = request.user
            appointment.property = property_obj
            appointment.save()

            # Notify the property owner about the new appointment
            create_notification(
                user=property_obj.owner,
                title="New Visit Request",
                message=(
                    f"{request.user.username} requested a visit to "
                    f"'{property_obj.title}' on {appointment.date}."
                ),
                notification_type='appointment',
                link=f'/properties/{property_obj.pk}/'
            )

            messages.success(
                request,
                "Visit request sent! You'll receive confirmation shortly."
            )
            return redirect('properties:property_detail', pk=pk)
    else:
        form = AppointmentForm()

    context = {
        'form': form,
        'property': property_obj,
    }
    return render(request, 'properties/book_appointment.html', context)


# ------------------------------------------------------------
# MANAGE APPOINTMENTS (Agent View)
# View and manage incoming appointment requests.
# ------------------------------------------------------------
@login_required
def manage_appointments_view(request):
    """Manage property visit appointments."""
    user = request.user

    if user.profile.is_agent:
        # Agents see appointments for their properties
        appointments = Appointment.objects.filter(
            property__owner=user
        ).select_related('user', 'property')
    else:
        # Buyers see their own appointment requests
        appointments = Appointment.objects.filter(
            user=user
        ).select_related('property', 'property__owner')

    context = {
        'appointments': appointments,
    }
    return render(request, 'properties/manage_appointments.html', context)


# ------------------------------------------------------------
# UPDATE APPOINTMENT STATUS
# Allows agents to confirm or cancel appointments.
# ------------------------------------------------------------
@login_required
@require_POST
def update_appointment_view(request, pk, action):
    """Confirm, cancel, or complete an appointment."""
    appointment = get_object_or_404(Appointment, pk=pk)

    # Only the property owner can update appointment status
    if appointment.property.owner != request.user:
        messages.error(request, "You don't have permission to update this appointment.")
        return redirect('properties:manage_appointments')

    # Validate the action parameter
    valid_actions = ('confirm', 'cancel', 'complete')
    if action not in valid_actions:
        messages.error(request, "Invalid action.")
        return redirect('properties:manage_appointments')

    if action == 'confirm':
        appointment.status = 'confirmed'
        create_notification(
            user=appointment.user,
            title="Appointment Confirmed",
            message=(
                f"Your visit to '{appointment.property.title}' "
                f"on {appointment.date} at {appointment.time} has been confirmed."
            ),
            notification_type='appointment'
        )
        messages.success(request, "Appointment confirmed.")
    elif action == 'cancel':
        appointment.status = 'cancelled'
        create_notification(
            user=appointment.user,
            title="Appointment Cancelled",
            message=(
                f"Your visit to '{appointment.property.title}' "
                f"on {appointment.date} has been cancelled."
            ),
            notification_type='appointment'
        )
        messages.warning(request, "Appointment cancelled.")
    elif action == 'complete':
        appointment.status = 'completed'
        messages.success(request, "Appointment marked as completed.")

    appointment.save()
    return redirect('properties:manage_appointments')


# ============================================================
# MESSAGING VIEWS
# Internal messaging system between buyers and agents.
# ============================================================

# ------------------------------------------------------------
# MESSAGE INBOX
# Displays all conversations/messages for the current user.
# ------------------------------------------------------------
@login_required
def inbox_view(request):
    """Display message inbox."""
    messages_list = Message.objects.filter(
        Q(sender=request.user) | Q(receiver=request.user)
    ).select_related('sender', 'receiver', 'property').order_by('-created_at')

    # Group messages by conversation partner
    conversations = {}
    for msg in messages_list:
        # Determine the "other" user in the conversation
        partner = msg.receiver if msg.sender == request.user else msg.sender
        if partner.id not in conversations:
            conversations[partner.id] = {
                'partner': partner,
                'last_message': msg,
                'unread_count': 0,
            }
        if msg.receiver == request.user and not msg.is_read:
            conversations[partner.id]['unread_count'] += 1

    context = {
        'conversations': conversations.values(),
    }
    return render(request, 'properties/inbox.html', context)


# ------------------------------------------------------------
# SEND MESSAGE
# Compose and send a message to another user.
# Can optionally be about a specific property.
# ------------------------------------------------------------
@login_required
def send_message_view(request, recipient_id=None, property_id=None):
    """Send a message to another user. Requires a valid recipient."""
    if not recipient_id:
        messages.error(request, "No recipient specified.")
        return redirect('properties:inbox')

    recipient = get_object_or_404(User, pk=recipient_id)
    property_obj = get_object_or_404(Property, pk=property_id) if property_id else None

    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.sender = request.user
            message.receiver = recipient
            if property_obj:
                message.property = property_obj
            message.save()

            # Notify the receiver
            create_notification(
                user=recipient,
                title="New Message",
                message=f"You have a new message from {request.user.username}: {message.subject}",
                notification_type='message',
                link='/messages/inbox/'
            )

            messages.success(request, "Message sent!")
            return redirect('properties:inbox')
    else:
        form = MessageForm()

    context = {
        'form': form,
        'recipient': recipient,
        'property': property_obj,
    }
    return render(request, 'properties/send_message.html', context)


# ------------------------------------------------------------
# CONVERSATION VIEW
# Displays all messages in a conversation with a specific user.
# ------------------------------------------------------------
@login_required
def conversation_view(request, user_id):
    """View conversation with a specific user."""
    other_user = get_object_or_404(User, pk=user_id)

    # Get all messages between the two users
    conversation_messages = Message.objects.filter(
        Q(sender=request.user, receiver=other_user) |
        Q(sender=other_user, receiver=request.user)
    ).select_related('property').order_by('created_at')

    # Mark unread messages from the other user as read
    conversation_messages.filter(
        sender=other_user,
        receiver=request.user,
        is_read=False
    ).update(is_read=True)

    context = {
        'other_user': other_user,
        'messages': conversation_messages,
    }
    return render(request, 'properties/conversation.html', context)


# ============================================================
# NOTIFICATION VIEWS
# ============================================================

@login_required
def notifications_view(request):
    """Display user notifications."""
    notifications = Notification.objects.filter(
        user=request.user
    )[:50]

    context = {
        'notifications': notifications,
    }
    return render(request, 'properties/notifications.html', context)


@login_required
@require_POST
def mark_notification_read_view(request, pk):
    """Mark a notification as read."""
    notification = get_object_or_404(
        Notification, pk=pk, user=request.user
    )
    notification.is_read = True
    notification.save()

    if notification.link:
        return redirect(notification.link)
    return redirect('properties:notifications')


@login_required
@require_POST
def mark_all_notifications_read_view(request):
    """Mark all notifications as read."""
    Notification.objects.filter(
        user=request.user,
        is_read=False
    ).update(is_read=True)
    messages.success(request, "All notifications marked as read.")
    return redirect('properties:notifications')


# ============================================================
# MORTGAGE CALCULATOR VIEW
# ============================================================

def mortgage_calculator_view(request):
    """Mortgage payment calculator."""
    result = None

    if request.method == 'POST':
        form = MortgageCalculatorForm(request.POST)
        if form.is_valid():
            result = calculate_mortgage(
                principal=form.cleaned_data['loan_amount'],
                annual_rate=form.cleaned_data['interest_rate'],
                years=form.cleaned_data['duration_years']
            )
    else:
        form = MortgageCalculatorForm()

    context = {
        'form': form,
        'result': result,
    }
    return render(request, 'properties/mortgage_calculator.html', context)


# ============================================================
# CURRENCY CONVERTER VIEW
# ============================================================

def currency_converter_view(request):
    """Currency conversion tool."""
    result = None

    if request.method == 'POST':
        amount = request.POST.get('amount', 0)
        from_currency = request.POST.get('from_currency', 'USD')
        to_currency = request.POST.get('to_currency', 'XAF')

        try:
            amount = float(amount)
            result = convert_currency(amount, from_currency, to_currency)
        except (ValueError, TypeError):
            messages.error(request, "Invalid amount.")

    context = {
        'result': result,
        'currencies': [
            ('USD', 'US Dollar'),
            ('EUR', 'Euro'),
            ('GBP', 'British Pound'),
            ('XAF', 'Central African CFA'),
            ('NGN', 'Nigerian Naira'),
            ('KES', 'Kenyan Shilling'),
            ('ZAR', 'South African Rand'),
            ('CAD', 'Canadian Dollar'),
            ('AUD', 'Australian Dollar'),
        ],
    }
    return render(request, 'properties/currency_converter.html', context)


# ============================================================
# DOCUMENT UPLOAD VIEW
# ============================================================

@login_required
def upload_document_view(request, property_pk):
    """Upload a document for a property."""
    property_obj = get_object_or_404(Property, pk=property_pk)

    # Only the property owner can upload documents
    if property_obj.owner != request.user:
        messages.error(request, "You can only upload documents for your own properties.")
        return redirect('properties:property_detail', pk=property_pk)

    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.property = property_obj
            doc.uploaded_by = request.user
            doc.save()
            messages.success(request, "Document uploaded successfully!")
            return redirect('properties:property_detail', pk=property_pk)
    else:
        form = DocumentForm()

    context = {
        'form': form,
        'property': property_obj,
    }
    return render(request, 'properties/upload_document.html', context)


# ============================================================
# LEASE AGREEMENT GENERATION (PDF)
# ============================================================

@login_required
def generate_lease_view(request, property_pk):
    """Generate a lease agreement PDF for a property."""
    property_obj = get_object_or_404(Property, pk=property_pk)

    if property_obj.owner != request.user and not request.user.profile.is_admin_user:
        messages.error(request, "Permission denied.")
        return redirect('properties:property_detail', pk=property_pk)

    # Simple text-based lease generation
    # In production, use ReportLab or WeasyPrint for proper PDF
    lease_content = f"""
LEASE AGREEMENT
================

Property: {property_obj.title}
Location: {property_obj.location}, {property_obj.city}
Area: {property_obj.area_sqm} m²
Bedrooms: {property_obj.bedrooms}
Bathrooms: {property_obj.bathrooms}

Owner: {property_obj.owner.get_full_name() or property_obj.owner.username}
Date: {timezone.now().strftime('%B %d, %Y')}

This lease agreement is between the property owner and the tenant
for the property described above.

Monthly Rent: {property_obj.price:,.2f}
Lease Duration: 12 months

Terms and conditions apply.

Signed: _______________________
Date: _______________________
"""

    response = HttpResponse(lease_content, content_type='text/plain')
    response['Content-Disposition'] = f'attachment; filename="lease_{property_obj.title}.txt"'
    return response


# ============================================================
# PROPERTY ANALYTICS VIEW (Agent Dashboard)
# ============================================================

@login_required
def property_analytics_view(request, pk):
    """View analytics for a specific property."""
    property_obj = get_object_or_404(Property, pk=pk)

    # Only the owner can view analytics
    if property_obj.owner != request.user:
        messages.error(request, "You can only view analytics for your own properties.")
        return redirect('properties:property_detail', pk=pk)

    # View counts over time (last 30 days) using TruncDate for cross-DB compatibility
    thirty_days_ago = timezone.now() - timedelta(days=30)
    daily_views = PropertyView.objects.filter(
        property=property_obj,
        viewed_at__gte=thirty_days_ago
    ).annotate(
        date=TruncDate('viewed_at')
    ).values('date').annotate(count=Count('id')).order_by('date')

    # Summary stats
    total_views = property_obj.view_count
    total_favorites = property_obj.favorite_count
    total_inquiries = Message.objects.filter(property=property_obj).count()
    total_appointments = Appointment.objects.filter(property=property_obj).count()

    # Conversion rate: appointments / views
    conversion_rate = 0
    if total_views > 0:
        conversion_rate = round((total_appointments / total_views) * 100, 1)

    context = {
        'property': property_obj,
        'daily_views': daily_views,
        'total_views': total_views,
        'total_favorites': total_favorites,
        'total_inquiries': total_inquiries,
        'total_appointments': total_appointments,
        'conversion_rate': conversion_rate,
    }
    return render(request, 'properties/property_analytics.html', context)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_client_ip(request):
    """Extract client IP address from the request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


# ============================================================
# AJAX ENDPOINTS
# Used for dynamic frontend interactions.
# ============================================================

@login_required
def check_availability_view(request):
    """Check if a property is available for a given date."""
    property_id = request.GET.get('property_id')
    date_str = request.GET.get('date')

    if not property_id or not date_str:
        return JsonResponse({'error': 'Missing parameters'}, status=400)

    try:
        check_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return JsonResponse({'error': 'Invalid date format'}, status=400)

    # Check if there's already an appointment on this date
    existing = Appointment.objects.filter(
        property_id=property_id,
        date=check_date,
        status__in=['pending', 'confirmed']
    ).exists()

    return JsonResponse({
        'available': not existing,
        'date': date_str,
    })
