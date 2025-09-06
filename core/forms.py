from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={
            'placeholder': "Enter username",
            'class' : "w-full py-4 px-6 rounded-xl"
        }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
            'placeholder' : "Enter password",
            'class' : "w-full py-4 px-6 rounded-xl"
        }))

class SignupForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

        username = forms.CharField(widget=forms.TextInput(attrs={
            'placeholder': "Enter username",
            'class' : "w-full py-4 px-6 rounded-xl"
        }))
        email = forms.CharField(widget=forms.EmailInput(attrs={
            'placeholder' : "Enter email address",
            'class' : "w-full py-4 px-6 rounded-xl"
        }))
        password1 = forms.CharField(widget=forms.PasswordInput(attrs={
            'placeholder' : "Enter password",
            'class' : "w-full py-4 px-6 rounded-xl"
        }))
        password2 = forms.CharField(widget=forms.PasswordInput(attrs={
            'placeholder' : "Confirm password",
            'class' : "w-full py-4 px-6 rounded-xl"
        }))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Copy widgets defined in Meta onto the actual form fields
        for name in ("username", "email", "password1", "password2"):
            meta_field = getattr(self.Meta, name, None)
            if meta_field is not None and hasattr(meta_field, "widget"):
                self.fields[name].widget = meta_field.widget

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if User.objects.filter(email=email).exists():
            raise ValidationError("This email address is already in use.")
        return email