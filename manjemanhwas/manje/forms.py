from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

User = get_user_model()


class SimpleRegisterForm(forms.ModelForm):
    """Simplified registration form with minimal requirements."""
    username = forms.CharField(
        max_length=150,
        required=True,
        help_text="Choose a username (letters, numbers, and @/./+/-/_ only)",
        widget=forms.TextInput(attrs={
            'placeholder': 'Choose a username',
            'class': 'form-input'
        })
    )
    email = forms.EmailField(
        required=False,
        help_text="Optional — for account recovery",
        widget=forms.EmailInput(attrs={
            'placeholder': 'your@email.com (optional)',
            'class': 'form-input'
        })
    )
    password = forms.CharField(
        required=True,
        min_length=6,
        help_text="At least 6 characters",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Create a password',
            'class': 'form-input'
        })
    )
    password_confirm = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Confirm password',
            'class': 'form-input'
        })
    )

    class Meta:
        model = User
        fields = ('username', 'email')

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise ValidationError("This username is already taken.")
        return username

    def clean_password_confirm(self):
        password = self.cleaned_data.get('password')
        password_confirm = self.cleaned_data.get('password_confirm')
        if password and password_confirm and password != password_confirm:
            raise ValidationError("Passwords don't match.")
        return password_confirm

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


# Keep the old form name for backward compatibility
RegisterForm = SimpleRegisterForm


class SeriesForm(forms.ModelForm):
    class Meta:
        # Include content_type and cover_image for creator uploads
        from .models import Series
        model = Series
        fields = ('title', 'description', 'content_type', 'cover_image')
        widgets = {
            'content_type': forms.Select(attrs={'class': 'form-input'}),
            'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-input'}),
        }


class ChapterUploadForm(forms.Form):
    title = forms.CharField(required=False)
    number = forms.IntegerField(min_value=1)
    # images will be handled via a raw <input type="file" name="images" multiple> in the template


class ProfileForm(forms.ModelForm):
    class Meta:
        from .models import UserProfile
        model = UserProfile
        fields = ('display_name', 'bio', 'avatar')
        widgets = {
            'display_name': forms.TextInput(attrs={'class': 'form-input'}),
            'bio': forms.Textarea(attrs={'class': 'form-input', 'rows': 4}),
        }
