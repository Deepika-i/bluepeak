from django.db import models

from .constants import LOCATIONS, PROJECT_TYPES


class Project(models.Model):
    CATEGORY_CHOICES = [
        ("residential", "Residential"),
        ("commercial", "Commercial"),
        ("interior", "Interior"),
        ("renovation", "Renovation"),
    ]

    title = models.CharField(max_length=120)
    city = models.CharField(max_length=60)
    area_sqft = models.PositiveIntegerField(help_text="Built-up area in sq.ft")
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    image = models.CharField(
        max_length=200,
        help_text="Path inside static/images, e.g. projects/pr1.png",
    )
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title

    @property
    def area_display(self):
        return f"{self.area_sqft:,} Sq.ft"


class ConsultationRequest(models.Model):
    """Saved from the 'Talk to Our Expert' form on the home page."""

    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    project_type = models.CharField(max_length=30, choices=PROJECT_TYPES)
    location = models.CharField(max_length=40, choices=LOCATIONS, default="Chennai")
    verified_via = models.CharField(
        max_length=10, blank=True, help_text="OTP channel the customer verified (phone/email)"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.get_project_type_display()}"


class ContactMessage(models.Model):
    """Saved from the 'Send Us a Message' form on the contact page."""

    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=15)
    project_type = models.CharField(max_length=30, choices=PROJECT_TYPES)
    location = models.CharField(max_length=40, choices=LOCATIONS, default="Chennai")
    message = models.TextField(blank=True)
    verified_via = models.CharField(
        max_length=10, blank=True, help_text="OTP channel the customer verified (phone/email)"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} <{self.email}>"
