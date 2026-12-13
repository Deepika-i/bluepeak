import re

from django import forms

from .constants import LOCATIONS, PROJECT_TYPES
from .models import ConsultationRequest, ContactMessage

PHONE_RE = re.compile(r"^[6-9]\d{9}$")


def _clean_phone(value):
    digits = re.sub(r"[\s\-]", "", value or "")
    if digits.startswith("+91"):
        digits = digits[3:]
    if not PHONE_RE.match(digits):
        raise forms.ValidationError("Enter a valid 10-digit Indian mobile number.")
    return digits


def _clean_name(value):
    value = (value or "").strip()
    if len(value) < 2:
        raise forms.ValidationError("Please enter your name.")
    return value


class ConsultationForm(forms.ModelForm):
    project_type = forms.ChoiceField(
        choices=PROJECT_TYPES,
        error_messages={
            "required": "Please select a project type.",
            "invalid_choice": "Please select a project type.",
        },
    )

    class Meta:
        model = ConsultationRequest
        fields = ["name", "phone", "email", "project_type", "location"]

    def clean_name(self):
        return _clean_name(self.cleaned_data.get("name"))

    def clean_phone(self):
        return _clean_phone(self.cleaned_data.get("phone"))


class ContactForm(forms.ModelForm):
    project_type = forms.ChoiceField(
        choices=PROJECT_TYPES,
        error_messages={
            "required": "Please select a project type.",
            "invalid_choice": "Please select a project type.",
        },
    )

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "phone", "project_type", "location", "message"]

    def clean_name(self):
        return _clean_name(self.cleaned_data.get("name"))

    def clean_phone(self):
        return _clean_phone(self.cleaned_data.get("phone"))
