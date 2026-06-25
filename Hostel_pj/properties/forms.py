# properties/forms.py
"""
All Django forms for the Real Estate platform.
Each form class handles input validation and Bootstrap widget styling.
"""

from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import (
    UserProfile, Property, PropertyImage, PropertyType,
    Favorite, Appointment, Review, Message, Document
)


# ============================================================
# AUTHENTICATION FORMS
# ============================================================

class UserRegistrationForm(UserCreationForm):
    """Register a new account with role selection."""

    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address'}))
    role = forms.ChoiceField(
        choices=[('buyer', 'Buyer / Tenant'), ('agent', 'Agent / Owner')],
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
    phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone (optional)'}))

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password1', 'password2', 'role', 'phone']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Password'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Confirm password'})

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email


class LoginForm(forms.Form):
    """Simple username/email + password login."""

    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username or email'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))


class PasswordResetRequestForm(forms.Form):
    """Request a password reset link via email."""

    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Your email address'}))


# ============================================================
# PROFILE FORMS
# ============================================================

class UserProfileForm(forms.ModelForm):
    """Edit profile details.  NOTE: role is deliberately excluded
    to prevent privilege escalation — role changes go through admin only."""

    class Meta:
        model = UserProfile
        fields = ['phone', 'address', 'city', 'country', 'bio', 'avatar']
        widgets = {
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.TextInput(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'country': forms.TextInput(attrs={'class': 'form-control'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'avatar': forms.FileInput(attrs={'class': 'form-control'}),
        }


class UserUpdateForm(forms.ModelForm):
    """Edit Django User fields (name, email)."""

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }


# ============================================================
# PROPERTY FORMS
# ============================================================

class PropertyForm(forms.ModelForm):
    """Create or edit a property listing."""

    amenities_input = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Pool, Garage, Garden, AC'}),
        help_text="Separate amenities with commas",
    )

    class Meta:
        model = Property
        fields = [
            'title', 'description', 'property_type', 'price', 'is_for_rent',
            'location', 'city', 'country', 'bedrooms', 'bathrooms', 'area_sqm',
            'status', 'latitude', 'longitude',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'property_type': forms.Select(attrs={'class': 'form-control'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'is_for_rent': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'country': forms.TextInput(attrs={'class': 'form-control', 'value': 'Cameroon'}),
            'bedrooms': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'bathrooms': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'area_sqm': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['amenities_input'].initial = self.instance.amenities


class PropertyImageForm(forms.ModelForm):
    """Upload a single property photo."""

    class Meta:
        model = PropertyImage
        fields = ['image', 'caption', 'is_primary', 'order']
        widgets = {
            'image': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'caption': forms.TextInput(attrs={'class': 'form-control'}),
            'is_primary': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'order': forms.NumberInput(attrs={'class': 'form-control'}),
        }


# Inline formset: manage multiple images on one property
PropertyImageFormSet = forms.inlineformset_factory(
    Property, PropertyImage, form=PropertyImageForm, extra=3, can_delete=True
)


# ============================================================
# SEARCH / FILTER FORM
# ============================================================

class PropertySearchForm(forms.Form):
    """Filter property listings by various criteria."""

    query = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Search...'}))
    location = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City or area'}))
    property_type = forms.ModelChoiceField(queryset=PropertyType.objects.all(), required=False, empty_label='All Types', widget=forms.Select(attrs={'class': 'form-control'}))
    min_price = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Min price'}))
    max_price = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Max price'}))
    bedrooms = forms.IntegerField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Min bedrooms'}))
    status = forms.ChoiceField(choices=[('', 'All Statuses')] + Property.STATUS_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-control'}))
    is_for_rent = forms.NullBooleanField(
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'}, choices=[('', 'Buy or Rent'), ('true', 'For Rent'), ('false', 'For Sale')]),
    )


# ============================================================
# REVIEW FORM
# ============================================================

class ReviewForm(forms.ModelForm):
    """Leave a rating and comment on a property."""

    RATING_CHOICES = [(i, f'{i} Star{"s" if i > 1 else ""}') for i in range(1, 6)]
    rating = forms.ChoiceField(choices=RATING_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))

    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Write your review...'}),
        }


# ============================================================
# APPOINTMENT FORM
# ============================================================

class AppointmentForm(forms.ModelForm):
    """Request a property visit."""

    class Meta:
        model = Appointment
        fields = ['date', 'time', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


# ============================================================
# MESSAGE FORM
# ============================================================

class MessageForm(forms.ModelForm):
    """Send a direct message to another user."""

    class Meta:
        model = Message
        fields = ['subject', 'content']
        widgets = {
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Subject'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Your message...'}),
        }


# ============================================================
# DOCUMENT UPLOAD FORM
# ============================================================

ALLOWED_DOC_EXTENSIONS = ['.pdf', '.doc', '.docx', '.txt', '.png', '.jpg', '.jpeg']
MAX_DOC_SIZE = 10 * 1024 * 1024  # 10 MB


class DocumentForm(forms.ModelForm):
    """Upload legal documents for a property with validation."""

    class Meta:
        model = Document
        fields = ['document_type', 'title', 'file']
        widgets = {
            'document_type': forms.Select(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def clean_file(self):
        import os
        f = self.cleaned_data.get('file')
        if f:
            ext = os.path.splitext(f.name)[1].lower()
            if ext not in ALLOWED_DOC_EXTENSIONS:
                raise forms.ValidationError(f"File type '{ext}' not allowed. Allowed: {', '.join(ALLOWED_DOC_EXTENSIONS)}")
            if f.size > MAX_DOC_SIZE:
                raise forms.ValidationError(f"File too large ({f.size / 1024 / 1024:.1f} MB). Max is {MAX_DOC_SIZE / 1024 / 1024:.0f} MB.")
        return f


# ============================================================
# MORTGAGE CALCULATOR FORM
# ============================================================

class MortgageCalculatorForm(forms.Form):
    """Calculate monthly mortgage payments."""

    loan_amount = forms.DecimalField(min_value=1, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '1000'}))
    interest_rate = forms.DecimalField(min_value=0, max_value=100, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}))
    duration_years = forms.IntegerField(min_value=1, max_value=50, widget=forms.NumberInput(attrs={'class': 'form-control'}))
