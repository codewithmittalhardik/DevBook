from django import forms
from django.contrib.auth.models import User
from allauth.socialaccount.forms import SignupForm
from .models import Profile, Project

# 1. USER REGISTRATION FORM
class SocialSignupForm(SignupForm):
    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Choose a username'
        }),
        help_text='This username will be used for your DevBook profile.'
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if not username:
            raise forms.ValidationError('Please enter a username.')
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def save(self, request):
        user = super().save(request)
        user.username = self.cleaned_data['username']
        user.save(update_fields=['username'])
        return user


class SignUpForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control',
        'placeholder': 'Choose a strong password'
    }))
    
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control',
        'placeholder': 'Repeat password'
    }))

    class Meta:
        model = User
        fields = ['username', 'email', 'password']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter username'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter email address'}),
        }

    # Custom clean method to make sure both passwords match
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password != confirm_password:
            raise forms.ValidationError("Passwords do not match!")
        return cleaned_data


# 2. USER PROFILE UPDATE FORM
class ProfileForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter a username'}),
        help_text='Choose a username that other members will see.'
    )
    bio = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Tell us about your tech journey...'}),
    )
    linkedin_url = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://linkedin.com/in/username'}),
    )
    new_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Set new password'}),
        help_text='Set a password if you want to log in using username and password.'
    )
    confirm_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm new password'}),
    )

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if self.user:
            self.fields['username'].initial = self.user.username
            self.fields['bio'].initial = getattr(self.user.profile, 'bio', '')
            self.fields['linkedin_url'].initial = getattr(self.user.profile, 'linkedin_url', '')
            if not self.user.has_usable_password():
                self.fields['new_password'].help_text = 'You logged in via social auth. Set a password here so you can also log in using your username and password.'

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if not username:
            raise forms.ValidationError('Please enter a username.')
        if User.objects.filter(username__iexact=username).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get('new_password')
        confirm_password = cleaned_data.get('confirm_password')

        if new_password or confirm_password:
            if not new_password:
                self.add_error('new_password', 'Please enter a password.')
            elif not confirm_password:
                self.add_error('confirm_password', 'Please confirm your password.')
            elif new_password != confirm_password:
                self.add_error('confirm_password', 'Passwords do not match.')
            elif len(new_password) < 6:
                self.add_error('new_password', 'Password must be at least 6 characters long.')
        return cleaned_data

    def save(self, commit=True):
        self.user.username = self.cleaned_data['username']
        new_password = self.cleaned_data.get('new_password')
        if new_password:
            self.user.set_password(new_password)
            if commit:
                self.user.save()
        else:
            if commit:
                self.user.save(update_fields=['username'])

        profile, _ = Profile.objects.get_or_create(user=self.user)
        profile.bio = self.cleaned_data.get('bio', '')
        profile.linkedin_url = self.cleaned_data.get('linkedin_url', '')
        if commit:
            profile.save()
        return profile



# 3. PROJECT SUBMISSION FORM (CRUD)
class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        # We explicitly skip 'user' because we attach the logged-in user automatically in views.py
        fields = ['title', 'description', 'tech_stack', 'github_link', 'live_link']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Project Title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'What features did you build?'}),
            'tech_stack': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Django, MySQL, JavaScript'}),
            'github_link': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'GitHub Repo Link'}),
            'live_link': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'Live Deployment Link (Optional)'}),
        }