# properties/forms.py
"""
Forms for the properties app.
Handles all user input validation for: registration, login,
profile editing, property CRUD, search, reviews, appointments,
and messaging.
"""

from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import (
    Profile, Property, PropertyImage, PropertyType,
    Favorite, Appointment, Review, Message, Document
)


# ============================================================
# USER REGISTRATION FORM
# Extends Django's UserCreationForm with additional fields
# needed for the real estate platform.
# ============================================================
class UserRegistrationForm(UserCreationForm):
    """Registration form with role selection and contact info."""

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email address'
        })
    )
    role = forms.ChoiceField(
        choices=[('buyer', 'Buyer/Tenant'), ('agent', 'Agent/Owner')],
        widget=forms.Select(attrs={'class': 'form-control'}),
        help_text="Select your role on the platform"
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Phone number'
        })
    )

    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'password1', 'password2', 'role', 'phone'
        ]
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Choose a username'
            }),
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'First name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Last name'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Apply bootstrap styling to password fields
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm password'
        })

    def clean_email(self):
        """Ensure email is unique across all users."""
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email


# ============================================================
# USER LOGIN FORM
# Simple authentication form with email/username and password.
# ============================================================
class LoginForm(forms.Form):
    """Login form for existing users."""

    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username or Email'
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password'
        })
    )


# ============================================================
# PROFILE EDIT FORM
# Allows users to update their profile information.
# ============================================================
class ProfileForm(forms.ModelForm):
    """Form for editing user profile details."""

    class Meta:
        model = Profile
        fields = [
            'phone', 'address', 'city',
            'country', 'bio', 'avatar'
        ]
        widgets = {
            'role': forms.Select(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Phone number'
            }),
            'address': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Street address'
            }),
            'city': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'City'
            }),
            'country': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Country'
            }),
            'bio': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Tell us about yourself...'
            }),
            'avatar': forms.FileInput(attrs={
                'class': 'form-control'
            }),
        }


# ============================================================
# USER UPDATE FORM
# For updating Django User fields (name, email).
# ============================================================
class UserUpdateForm(forms.ModelForm):
    """Form for updating basic user account information."""

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control'
            }),
        }


# ============================================================
# PROPERTY LISTING FORM
# Main form for creating and editing property listings.
# Includes all fields needed for a complete property listing.
# ============================================================
class PropertyForm(forms.ModelForm):
    """Form for creating and editing property listings."""

    # Comma-separated amenities input
    amenities_input = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., Pool, Garage, Garden, AC'
        }),
        help_text="Enter amenities separated by commas"
    )

    class Meta:
        model = Property
        fields = [
            'title', 'description', 'property_type', 'price',
            'is_for_rent', 'location', 'city', 'country',
            'bedrooms', 'bathrooms', 'area_sqm',
            'status', 'latitude', 'longitude'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Property listing title'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Describe the property in detail...'
            }),
            'property_type': forms.Select(attrs={
                'class': 'form-control'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Price',
                'step': '0.01'
            }),
            'is_for_rent': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Street address or area'
            }),
            'city': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'City'
            }),
            'country': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Country',
                'value': 'Cameroon'
            }),
            'bedrooms': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'bathrooms': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'area_sqm': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Area in m²'
            }),
            'status': forms.Select(attrs={
                'class': 'form-control'
            }),
            'latitude': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.000001',
                'placeholder': 'Latitude'
            }),
            'longitude': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.000001',
                'placeholder': 'Longitude'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Pre-populate amenities_input from existing data
        if self.instance and self.instance.pk:
            self.fields['amenities_input'].initial = self.instance.amenities


# ============================================================
# PROPERTY IMAGE UPLOAD FORM
# For uploading multiple images to a property listing.
# ============================================================
class PropertyImageForm(forms.ModelForm):
    """Form for uploading property images."""

    class Meta:
        model = PropertyImage
        fields = ['image', 'caption', 'is_primary', 'order']
        widgets = {
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'caption': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Image description'
            }),
            'is_primary': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'form-control'
            }),
        }


# Inline formset for managing multiple images at once
PropertyImageFormSet = forms.inlineformset_factory(
    Property,
    PropertyImage,
    form=PropertyImageForm,
    extra=3,
    can_delete=True
)


# ============================================================
# PROPERTY SEARCH / FILTER FORM
# Used on the property listing page to filter results.
# ============================================================
class PropertySearchForm(forms.Form):
    """Search and filter form for property listings."""

    # Text search across title, description, location
    query = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search properties...'
        })
    )
    location = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'City or area'
        })
    )
    property_type = forms.ModelChoiceField(
        queryset=PropertyType.objects.all(),
        required=False,
        empty_label='All Types',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    min_price = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Min price'
        })
    )
    max_price = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Max price'
        })
    )
    bedrooms = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Min bedrooms'
        })
    )
    status = forms.ChoiceField(
        choices=[('', 'All Statuses')] + Property.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    is_for_rent = forms.NullBooleanField(
        required=False,
        widget=forms.Select(
            attrs={'class': 'form-control'},
            choices=[
                ('', 'Buy or Rent'),
                ('true', 'For Rent'),
                ('false', 'For Sale'),
            ]
        )
    )


# ============================================================
# REVIEW FORM
# For leaving reviews and ratings on properties.
# ============================================================
class ReviewForm(forms.ModelForm):
    """Form for submitting a property review."""

    RATING_CHOICES = [(i, f'{i} Star{"s" if i > 1 else ""}') for i in range(1, 6)]

    rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Write your review here...'
            }),
        }


# ============================================================
# APPOINTMENT FORM
# For scheduling property visits.
# ============================================================
class AppointmentForm(forms.ModelForm):
    """Form for booking a property visit."""

    class Meta:
        model = Appointment
        fields = ['date', 'time', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Any special requests or notes...'
            }),
        }


# ============================================================
# MESSAGE FORM
# For sending internal messages between users.
# ============================================================
class MessageForm(forms.ModelForm):
    """Form for sending messages between buyers and agents."""

    class Meta:
        model = Message
        fields = ['subject', 'content']
        widgets = {
            'subject': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Message subject'
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Type your message...'
            }),
        }


# ============================================================
# DOCUMENT UPLOAD FORM
# For uploading legal documents related to properties.
# ============================================================
class DocumentForm(forms.ModelForm):
    """Form for uploading property documents with file validation."""

    ALLOWED_EXTENSIONS = ['.pdf', '.doc', '.docx', '.txt', '.png', '.jpg', '.jpeg']
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

    class Meta:
        model = Document
        fields = ['document_type', 'title', 'file']
        widgets = {
            'document_type': forms.Select(attrs={
                'class': 'form-control'
            }),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Document title'
            }),
            'file': forms.FileInput(attrs={
                'class': 'form-control'
            }),
        }

    def clean_file(self):
        """Validate file extension and size."""
        file = self.cleaned_data.get('file')
        if file:
            # Check file extension
            import os
            ext = os.path.splitext(file.name)[1].lower()
            if ext not in self.ALLOWED_EXTENSIONS:
                raise forms.ValidationError(
                    f"File type '{ext}' not allowed. "
                    f"Allowed types: {', '.join(self.ALLOWED_EXTENSIONS)}"
                )
            # Check file size
            if file.size > self.MAX_FILE_SIZE:
                raise forms.ValidationError(
                    f"File size ({file.size / 1024 / 1024:.1f}MB) exceeds "
                    f"maximum allowed size ({self.MAX_FILE_SIZE / 1024 / 1024:.0f}MB)."
                )
        return file


# ============================================================
# MORTGAGE CALCULATOR FORM
# For the mortgage calculator page.
# ============================================================
class MortgageCalculatorForm(forms.Form):
    """Form for the mortgage calculator tool."""

    loan_amount = forms.DecimalField(
        min_value=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Loan amount',
            'step': '1000'
        }),
        help_text="Total loan amount"
    )
    interest_rate = forms.DecimalField(
        min_value=0,
        max_value=100,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Interest rate (%)',
            'step': '0.1'
        }),
        help_text="Annual interest rate"
    )
    duration_years = forms.IntegerField(
        min_value=1,
        max_value=50,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Duration (years)'
        }),
        help_text="Loan duration in years"
    )


# ============================================================
# PASSWORD RESET FORM
# For password reset functionality.
# ============================================================
class PasswordResetRequestForm(forms.Form):
    """Form to request a password reset via email."""

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email address'
        })
    )
