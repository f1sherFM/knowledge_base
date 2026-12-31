from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _


class LoginForm(AuthenticationForm):
    username = forms.CharField(label=_("Username"))
    password = forms.CharField(label=_("Password"), widget=forms.PasswordInput)


class SignupForm(UserCreationForm):
    email = forms.EmailField(required=False, label=_("Email"))

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")
