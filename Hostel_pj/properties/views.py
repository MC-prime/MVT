# properties/views.py
"""
All view logic for the Real Estate platform.
Organized by feature section with clear comment blocks.

Sections:
  1. Authentication (register, login, logout, profile, password reset)
  2. Home & Property Browsing (home, list, detail, CRUD)
  3. Dashboards (buyer, agent, admin)
  4. Favorites
  5. Reviews
  6. Appointments
  7. Messaging
  8. Notifications
  9. Tools (mortgage calculator, currency converter)
  10. Documents & Lease
  11. AJAX helpers
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q, Count, Avg
from django.db.models.functions import TruncDate
from django.http import JsonResponse, HttpResponse, Http404
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import datetime, timedelta

from .models import (
    UserProfile, Property, PropertyImage, PropertyType,
    Favorite, Appointment, Review, Message,
    Notification, PropertyView, Document
)
from .forms import (
    UserRegistrationForm, LoginForm, PasswordResetRequestForm,
    UserProfileForm, UserUpdateForm,
    PropertyForm, PropertyImageFormSet, PropertySearchForm,
    ReviewForm, AppointmentForm, MessageForm, DocumentForm,
    MortgageCalculatorForm
)
from .decorators import role_required, agent_required, admin_required, buyer_required
from .utils import (
    create_notification, record_property_view,
    get_recommended_properties, calculate_mortgage,
    get_comparison_data, convert_currency, generate_lease_text
)


# ============================================================
# 1. AUTHENTICATION
# ============================================================

def register_view(request):
    """Create a new user account and auto-login."""
    if request.user.is_authenticated:
        return redirect('properties:home')
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            profile = user.profile
            profile.role = form.cleaned_data['role']
            if form.cleaned_data.get('phone'):
                profile.phone = form.cleaned_data['phone']
            profile.save()
            login(request, user)
            messages.success(request, f"Welcome {user.first_name}! Your account is ready.")
            return redirect('properties:home')
    else:
        form = UserRegistrationForm()
    return render(request, 'properties/register.html', {'form': form})


def login_view(request):
    """Authenticate and redirect.  Supports both username and email login.
    Validates 'next' URL to prevent open-redirect attacks."""
    if request.user.is_authenticated:
        return redirect('properties:home')
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            user = authenticate(request, username=form.cleaned_data['username'],
                                password=form.cleaned_data['password'])
            if not user:
                # Try email lookup as fallback
                try:
                    u = User.objects.get(email=form.cleaned_data['username'])
                    user = authenticate(request, username=u.username, password=form.cleaned_data['password'])
                except User.DoesNotExist:
                    pass
            if user:
                login(request, user)
                messages.success(request, f"Welcome back, {user.first_name or user.username}!")
                next_url = request.GET.get('next', 'properties:home')
                if url_has_allowed_host_and_scheme(next_url, {request.get_host()}):
                    return redirect(next_url)
                return redirect('properties:home')
            messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm()
    return render(request, 'properties/login.html', {'form': form})


@login_required
@require_POST
def logout_view(request):
    """Log out — POST-only for CSRF safety."""
    logout(request)
    messages.info(request, "You've been logged out.")
    return redirect('properties:home')


@login_required
def profile_view(request):
    """Display the current user's profile and related data."""
    profile = request.user.profile
    agent_properties = Property.objects.filter(owner=request.user)[:5] if profile.is_agent else []
    favorites = Favorite.objects.filter(user=request.user).select_related('property')[:5]
    return render(request, 'properties/profile.html', {
        'profile': profile, 'agent_properties': agent_properties, 'favorites': favorites,
    })


@login_required
def edit_profile_view(request):
    """Edit account info and profile details."""
    user = request.user
    profile = user.profile
    if request.method == 'POST':
        uf = UserUpdateForm(request.POST, instance=user)
        pf = UserProfileForm(request.POST, request.FILES, instance=profile)
        if uf.is_valid() and pf.is_valid():
            uf.save()
            pf.save()
            messages.success(request, "Profile updated!")
            return redirect('properties:profile')
    else:
        uf = UserUpdateForm(instance=user)
        pf = UserProfileForm(instance=profile)
    return render(request, 'properties/edit_profile.html', {'user_form': uf, 'profile_form': pf})


def password_reset_view(request):
    """Request a password reset (sends email in production)."""
    if request.method == 'POST':
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            # In production: generate token + send email
            messages.success(request, "If an account exists with that email, a reset link has been sent.")
            return redirect('properties:login')
    else:
        form = PasswordResetRequestForm()
    return render(request, 'properties/password_reset.html', {'form': form})


# ============================================================
# 2. HOME & PROPERTY BROWSING
# ============================================================

def home_view(request):
    """Landing page: featured properties, categories, recommendations."""
    featured = Property.objects.filter(status='available', is_approved=True) \
        .select_related('property_type', 'owner').prefetch_related('images')[:6]
    property_types = PropertyType.objects.annotate(
        count=Count('properties', filter=Q(properties__is_approved=True))
    )
    recommended = get_recommended_properties(request.user, limit=4) if request.user.is_authenticated else []
    return render(request, 'properties/home.html', {
        'featured_properties': featured, 'property_types': property_types,
        'recommended': recommended, 'search_form': PropertySearchForm(),
    })


def property_list_view(request):
    """Browse all approved properties with search + filters + pagination."""
    qs = Property.objects.filter(is_approved=True).select_related('property_type', 'owner').prefetch_related('images', 'reviews')
    form = PropertySearchForm(request.GET)
    if form.is_valid():
        q = form.cleaned_data.get('query')
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(location__icontains=q) | Q(city__icontains=q))
        loc = form.cleaned_data.get('location')
        if loc:
            qs = qs.filter(Q(city__icontains=loc) | Q(location__icontains=loc))
        pt = form.cleaned_data.get('property_type')
        if pt:
            qs = qs.filter(property_type=pt)
        mn = form.cleaned_data.get('min_price')
        if mn is not None:
            qs = qs.filter(price__gte=mn)
        mx = form.cleaned_data.get('max_price')
        if mx is not None:
            qs = qs.filter(price__lte=mx)
        br = form.cleaned_data.get('bedrooms')
        if br is not None:
            qs = qs.filter(bedrooms__gte=br)
        st = form.cleaned_data.get('status')
        if st:
            qs = qs.filter(status=st)
        rent = form.cleaned_data.get('is_for_rent')
        if rent is not None:
            qs = qs.filter(is_for_rent=rent)

    paginator = Paginator(qs, 12)
    page = paginator.get_page(request.GET.get('page'))
    return render(request, 'properties/property_list.html', {
        'page_obj': page, 'search_form': form, 'total_results': paginator.count,
    })


def property_detail_view(request, pk):
    """Full detail page: gallery, info, map, reviews, similar, documents."""
    prop = get_object_or_404(
        Property.objects.select_related('property_type', 'owner', 'owner__profile')
        .prefetch_related('images', 'reviews', 'documents'),
        pk=pk
    )
    if not prop.is_approved:
        if not request.user.is_authenticated or (request.user != prop.owner and not request.user.profile.is_admin_user):
            raise Http404("Property not found")
    record_property_view(prop, user=request.user if request.user.is_authenticated else None,
                         ip_address=get_client_ip(request))
    images = prop.images.all()
    reviews = prop.reviews.select_related('user').all()
    avg_rating = reviews.aggregate(a=Avg('rating'))['a'] or 0
    is_favorited = request.user.is_authenticated and Favorite.objects.filter(user=request.user, property=prop).exists()
    similar = Property.objects.filter(property_type=prop.property_type, is_approved=True, status='available') \
        .exclude(pk=prop.pk).select_related('property_type').prefetch_related('images')[:3]
    return render(request, 'properties/property_detail.html', {
        'property': prop, 'images': images, 'reviews': reviews,
        'avg_rating': round(avg_rating, 1), 'review_count': reviews.count(),
        'is_favorited': is_favorited, 'similar_properties': similar,
        'documents': prop.documents.all(),
    })


# ---- Property CRUD (agents only) ----

@login_required
@agent_required
def property_create_view(request):
    """Create a new listing — requires agent role."""
    if request.method == 'POST':
        form = PropertyForm(request.POST)
        img_formset = PropertyImageFormSet(request.POST, request.FILES, prefix='images')
        if form.is_valid() and img_formset.is_valid():
            prop = form.save(commit=False)
            prop.owner = request.user
            prop.amenities = form.cleaned_data.get('amenities_input', '')
            prop.save()
            img_formset.instance = prop
            img_formset.save()
            messages.success(request, "Listing created! It will appear after admin approval.")
            return redirect('properties:property_detail', pk=prop.pk)
    else:
        form = PropertyForm()
        img_formset = PropertyImageFormSet(prefix='images')
    return render(request, 'properties/property_form.html', {'form': form, 'image_formset': img_formset, 'action': 'Create'})


@login_required
def property_edit_view(request, pk):
    """Edit a listing — owner only."""
    prop = get_object_or_404(Property, pk=pk)
    if prop.owner != request.user:
        messages.error(request, "You can only edit your own listings.")
        return redirect('properties:property_detail', pk=pk)
    if request.method == 'POST':
        form = PropertyForm(request.POST, instance=prop)
        img_formset = PropertyImageFormSet(request.POST, request.FILES, instance=prop, prefix='images')
        if form.is_valid() and img_formset.is_valid():
            prop = form.save(commit=False)
            prop.amenities = form.cleaned_data.get('amenities_input', '')
            prop.save()
            img_formset.save()
            messages.success(request, "Listing updated!")
            return redirect('properties:property_detail', pk=prop.pk)
    else:
        form = PropertyForm(instance=prop)
        img_formset = PropertyImageFormSet(instance=prop, prefix='images')
    return render(request, 'properties/property_form.html', {
        'form': form, 'image_formset': img_formset, 'property': prop, 'action': 'Edit'
    })


@login_required
def property_delete_view(request, pk):
    """Delete a listing — owner or admin."""
    prop = get_object_or_404(Property, pk=pk)
    if prop.owner != request.user and not request.user.profile.is_admin_user:
        messages.error(request, "Permission denied.")
        return redirect('properties:property_detail', pk=pk)
    if request.method == 'POST':
        prop.delete()
        messages.success(request, "Listing deleted.")
        return redirect('properties:property_list')
    return render(request, 'properties/property_confirm_delete.html', {'property': prop})


# ============================================================
# 3. DASHBOARDS
# ============================================================

@login_required
def buyer_dashboard_view(request):
    """Buyer dashboard: favorites, saved searches, appointments."""
    favorites = Favorite.objects.filter(user=request.user).select_related('property', 'property__property_type')[:10]
    appointments = Appointment.objects.filter(user=request.user).select_related('property')[:10]
    recent_views = PropertyView.objects.filter(user=request.user).select_related('property')[:10]
    return render(request, 'properties/buyer_dashboard.html', {
        'favorites': favorites, 'appointments': appointments, 'recent_views': recent_views,
    })


@login_required
@agent_required
def agent_dashboard_view(request):
    """Agent dashboard: listings with stats, pending visits, messages."""
    my_properties = Property.objects.filter(owner=request.user).annotate(
        vc=Count('views'), fc=Count('favorites'), ic=Count('messages'),
    )
    pending_apt = Appointment.objects.filter(property__owner=request.user, status='pending') \
        .select_related('user', 'property')[:10]
    recent_msgs = Message.objects.filter(Q(sender=request.user) | Q(receiver=request.user)) \
        .select_related('sender', 'receiver', 'property')[:10]
    return render(request, 'properties/agent_dashboard.html', {
        'my_properties': my_properties, 'pending_appointments': pending_apt,
        'recent_messages': recent_msgs,
        'total_views': sum(p.vc for p in my_properties),
        'total_favorites': sum(p.fc for p in my_properties),
        'total_inquiries': sum(p.ic for p in my_properties),
    })


@login_required
@admin_required
def admin_dashboard_view(request):
    """Admin dashboard: stats, pending approvals, user management."""
    pending = Property.objects.filter(is_approved=False).select_related('owner', 'property_type')
    stats = {
        'total_users': User.objects.count(),
        'total_agents': UserProfile.objects.filter(role='agent').count(),
        'total_properties': Property.objects.count(),
        'approved': Property.objects.filter(is_approved=True).count(),
        'pending': pending.count(),
    }
    recent_users = User.objects.select_related('profile').order_by('-date_joined')[:10]
    all_users = User.objects.select_related('profile').order_by('-date_joined')[:20]
    all_listings = Property.objects.select_related('owner', 'property_type').order_by('-created_at')[:50]
    return render(request, 'properties/admin_dashboard.html', {
        'pending_listings': pending, 'stats': stats, 'recent_users': recent_users,
        'all_users': all_users, 'all_listings': all_listings,
    })


# ---- Admin actions ----

@login_required
@admin_required
@require_POST
def approve_listing_view(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    prop.is_approved = True
    prop.save()
    create_notification(prop.owner, "Listing Approved",
                        f"'{prop.title}' is now live.", 'listing_approved', f'/properties/{prop.pk}/')
    messages.success(request, f"'{prop.title}' approved.")
    return redirect('properties:admin_dashboard')


@login_required
@admin_required
@require_POST
def reject_listing_view(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    prop.is_approved = False
    prop.save()
    create_notification(prop.owner, "Listing Rejected",
                        f"'{prop.title}' needs review.", 'listing_rejected')
    messages.warning(request, f"'{prop.title}' rejected.")
    return redirect('properties:admin_dashboard')


@login_required
@admin_required
@require_POST
def suspend_user_view(request, pk):
    """Suspend a user by setting is_active=False."""
    target = get_object_or_404(User, pk=pk)
    if target == request.user:
        messages.error(request, "You can't suspend yourself.")
        return redirect('properties:admin_dashboard')
    target.is_active = False
    target.save()
    messages.success(request, f"User '{target.username}' has been suspended.")
    return redirect('properties:admin_dashboard')


@login_required
@admin_required
@require_POST
def unsuspend_user_view(request, pk):
    """Reactivate a suspended user."""
    target = get_object_or_404(User, pk=pk)
    target.is_active = True
    target.save()
    messages.success(request, f"User '{target.username}' has been reactivated.")
    return redirect('properties:admin_dashboard')


@login_required
@admin_required
@require_POST
def admin_delete_property_view(request, pk):
    """Admin can delete any property listing."""
    prop = get_object_or_404(Property, pk=pk)
    title = prop.title
    prop.delete()
    messages.success(request, f"'{title}' has been deleted.")
    return redirect('properties:admin_dashboard')


# ============================================================
# 4. FAVORITES
# ============================================================

@login_required
@require_POST
def toggle_favorite_view(request, pk):
    """Add/remove a property from the user's favorites (toggle)."""
    prop = get_object_or_404(Property, pk=pk)
    fav, created = Favorite.objects.get_or_create(user=request.user, property=prop)
    if not created:
        fav.delete()
        is_fav = False
    else:
        is_fav = True
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'is_favorited': is_fav, 'count': prop.favorite_count})
    return redirect('properties:property_detail', pk=pk)


@login_required
def favorites_view(request):
    """List all saved properties."""
    favs = Favorite.objects.filter(user=request.user).select_related('property', 'property__property_type').prefetch_related('property__images')
    return render(request, 'properties/favorites.html', {'favorites': favs})


# ============================================================
# 5. REVIEWS
# ============================================================

@login_required
def add_review_view(request, pk):
    """Submit a review — one per user per property."""
    prop = get_object_or_404(Property, pk=pk)
    if Review.objects.filter(user=request.user, property=prop).exists():
        messages.warning(request, "You've already reviewed this property.")
        return redirect('properties:property_detail', pk=pk)
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            r = form.save(commit=False)
            r.user = request.user
            r.property = prop
            r.rating = int(form.cleaned_data['rating'])
            r.save()
            create_notification(prop.owner, "New Review",
                                f"{request.user.username} left a {r.rating}-star review.", 'review',
                                f'/properties/{prop.pk}/')
            messages.success(request, "Review submitted!")
            return redirect('properties:property_detail', pk=pk)
    else:
        form = ReviewForm()
    return render(request, 'properties/add_review.html', {'form': form, 'property': prop})


# ============================================================
# 6. APPOINTMENTS
# ============================================================

@login_required
def book_appointment_view(request, pk):
    """Request a property visit."""
    prop = get_object_or_404(Property, pk=pk)
    if prop.owner == request.user:
        messages.warning(request, "You can't book a visit to your own property.")
        return redirect('properties:property_detail', pk=pk)
    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            apt = form.save(commit=False)
            apt.user = request.user
            apt.property = prop
            apt.save()
            create_notification(prop.owner, "Visit Request",
                                f"{request.user.username} wants to visit '{prop.title}' on {apt.date}.",
                                'appointment', f'/properties/{prop.pk}/')
            messages.success(request, "Visit request sent! Waiting for agent confirmation.")
            return redirect('properties:property_detail', pk=pk)
    else:
        form = AppointmentForm()
    return render(request, 'properties/book_appointment.html', {'form': form, 'property': prop})


@login_required
def manage_appointments_view(request):
    """View all appointments — agents see incoming, buyers see their own."""
    user = request.user
    if user.profile.is_agent:
        apts = Appointment.objects.filter(property__owner=user).select_related('user', 'property')
    else:
        apts = Appointment.objects.filter(user=user).select_related('property', 'property__owner')
    return render(request, 'properties/manage_appointments.html', {'appointments': apts})


@login_required
@require_POST
def update_appointment_view(request, pk, action):
    """Confirm, cancel, or complete an appointment — owner only."""
    apt = get_object_or_404(Appointment, pk=pk)
    if apt.property.owner != request.user:
        messages.error(request, "Permission denied.")
        return redirect('properties:manage_appointments')
    valid = ('confirm', 'cancel', 'complete')
    if action not in valid:
        messages.error(request, "Invalid action.")
        return redirect('properties:manage_appointments')
    if action == 'confirm':
        apt.status = 'confirmed'
        create_notification(apt.user, "Visit Confirmed",
                            f"Your visit to '{apt.property.title}' on {apt.date} is confirmed.", 'appointment')
        messages.success(request, "Confirmed.")
    elif action == 'cancel':
        apt.status = 'cancelled'
        create_notification(apt.user, "Visit Cancelled",
                            f"Your visit to '{apt.property.title}' on {apt.date} was cancelled.", 'appointment')
        messages.warning(request, "Cancelled.")
    else:
        apt.status = 'completed'
        messages.success(request, "Marked as completed.")
    apt.save()
    return redirect('properties:manage_appointments')


# ============================================================
# 7. MESSAGING
# ============================================================

@login_required
def inbox_view(request):
    """List conversations grouped by partner."""
    msgs = Message.objects.filter(Q(sender=request.user) | Q(receiver=request.user)) \
        .select_related('sender', 'receiver', 'property').order_by('-created_at')
    convos = {}
    for m in msgs:
        partner = m.receiver if m.sender == request.user else m.sender
        if partner.id not in convos:
            convos[partner.id] = {'partner': partner, 'last_message': m, 'unread': 0}
        if m.receiver == request.user and not m.is_read:
            convos[partner.id]['unread'] += 1
    return render(request, 'properties/inbox.html', {'conversations': convos.values()})


@login_required
def send_message_view(request, recipient_id, property_id=None):
    """Compose and send a message.  Requires a valid recipient."""
    recipient = get_object_or_404(User, pk=recipient_id)
    prop = get_object_or_404(Property, pk=property_id) if property_id else None
    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.sender = request.user
            msg.receiver = recipient
            if prop:
                msg.property = prop
            msg.save()
            create_notification(recipient, "New Message",
                                f"From {request.user.username}: {msg.subject}", 'message', '/messages/inbox/')
            messages.success(request, "Message sent!")
            return redirect('properties:inbox')
    else:
        form = MessageForm()
    return render(request, 'properties/send_message.html', {'form': form, 'recipient': recipient, 'property': prop})


@login_required
def conversation_view(request, user_id):
    """View the full chat history with another user."""
    other = get_object_or_404(User, pk=user_id)
    convo = Message.objects.filter(
        Q(sender=request.user, receiver=other) | Q(sender=other, receiver=request.user)
    ).select_related('property').order_by('created_at')
    # Mark incoming unread messages as read
    convo.filter(sender=other, receiver=request.user, is_read=False).update(is_read=True)
    return render(request, 'properties/conversation.html', {'other_user': other, 'messages': convo})


# ============================================================
# 8. NOTIFICATIONS
# ============================================================

@login_required
def notifications_view(request):
    notifs = Notification.objects.filter(user=request.user)[:50]
    return render(request, 'properties/notifications.html', {'notifications': notifs})


@login_required
@require_POST
def mark_notification_read_view(request, pk):
    n = get_object_or_404(Notification, pk=pk, user=request.user)
    n.is_read = True
    n.save()
    if n.link:
        return redirect(n.link)
    return redirect('properties:notifications')


@login_required
@require_POST
def mark_all_notifications_read_view(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    messages.success(request, "All notifications marked as read.")
    return redirect('properties:notifications')


# ============================================================
# 9. TOOLS
# ============================================================

def mortgage_calculator_view(request):
    """Calculate monthly mortgage payments."""
    result = None
    if request.method == 'POST':
        form = MortgageCalculatorForm(request.POST)
        if form.is_valid():
            result = calculate_mortgage(
                form.cleaned_data['loan_amount'],
                form.cleaned_data['interest_rate'],
                form.cleaned_data['duration_years']
            )
    else:
        form = MortgageCalculatorForm()
    return render(request, 'properties/mortgage_calculator.html', {'form': form, 'result': result})


def currency_converter_view(request):
    """Convert between currencies."""
    result = None
    if request.method == 'POST':
        try:
            amt = float(request.POST.get('amount', 0))
            fc = request.POST.get('from_currency', 'USD')
            tc = request.POST.get('to_currency', 'XAF')
            result = convert_currency(amt, fc, tc)
        except (ValueError, TypeError):
            messages.error(request, "Invalid amount.")
    currencies = [('USD', 'US Dollar'), ('EUR', 'Euro'), ('GBP', 'British Pound'),
                  ('XAF', 'CFA Franc'), ('NGN', 'Naira'), ('KES', 'Shilling'),
                  ('ZAR', 'Rand'), ('CAD', 'Canadian Dollar'), ('AUD', 'Australian Dollar')]
    return render(request, 'properties/currency_converter.html', {'result': result, 'currencies': currencies})


# ============================================================
# 10. DOCUMENTS & LEASE
# ============================================================

@login_required
def upload_document_view(request, property_pk):
    """Upload a legal document — owner only."""
    prop = get_object_or_404(Property, pk=property_pk)
    if prop.owner != request.user:
        messages.error(request, "Permission denied.")
        return redirect('properties:property_detail', pk=property_pk)
    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.property = prop
            doc.uploaded_by = request.user
            doc.save()
            messages.success(request, "Document uploaded!")
            return redirect('properties:property_detail', pk=property_pk)
    else:
        form = DocumentForm()
    return render(request, 'properties/upload_document.html', {'form': form, 'property': prop})


@login_required
def generate_lease_view(request, property_pk):
    """Download a lease agreement as a plain-text file.
    In production, replace with ReportLab/WeasyPrint for PDF."""
    prop = get_object_or_404(Property, pk=property_pk)
    if prop.owner != request.user and not request.user.profile.is_admin_user:
        messages.error(request, "Permission denied.")
        return redirect('properties:property_detail', pk=property_pk)
    text = generate_lease_text(prop, request.user.get_full_name() or request.user.username)
    resp = HttpResponse(text, content_type='text/plain')
    resp['Content-Disposition'] = f'attachment; filename="lease_{prop.title[:30]}.txt"'
    return resp


# ============================================================
# 11. ANALYTICS
# ============================================================

@login_required
def property_analytics_view(request, pk):
    """Agent view: per-property stats over the last 30 days."""
    prop = get_object_or_404(Property, pk=pk)
    if prop.owner != request.user:
        messages.error(request, "Permission denied.")
        return redirect('properties:property_detail', pk=pk)

    thirty_days_ago = timezone.now() - timedelta(days=30)
    daily_views = PropertyView.objects.filter(property=prop, viewed_at__gte=thirty_days_ago) \
        .annotate(date=TruncDate('viewed_at')).values('date').annotate(count=Count('id')).order_by('date')

    total_views = prop.view_count
    total_favorites = prop.favorite_count
    total_inquiries = Message.objects.filter(property=prop).count()
    total_appointments = Appointment.objects.filter(property=prop).count()
    conversion = round((total_appointments / total_views) * 100, 1) if total_views > 0 else 0

    return render(request, 'properties/property_analytics.html', {
        'property': prop, 'daily_views': daily_views,
        'total_views': total_views, 'total_favorites': total_favorites,
        'total_inquiries': total_inquiries, 'total_appointments': total_appointments,
        'conversion_rate': conversion,
    })


# ============================================================
# 12. HELPERS
# ============================================================

def get_client_ip(request):
    """Extract real client IP (trusts X-Forwarded-For behind a proxy)."""
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    return xff.split(',')[0].strip() if xff else request.META.get('REMOTE_ADDR')


@login_required
def check_availability_view(request):
    """AJAX: check if a date is already booked for a property."""
    prop_id = request.GET.get('property_id')
    date_str = request.GET.get('date')
    if not prop_id or not date_str:
        return JsonResponse({'error': 'Missing params'}, status=400)
    try:
        d = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return JsonResponse({'error': 'Bad date'}, status=400)
    taken = Appointment.objects.filter(property_id=prop_id, date=d, status__in=['pending', 'confirmed']).exists()
    return JsonResponse({'available': not taken, 'date': date_str})
