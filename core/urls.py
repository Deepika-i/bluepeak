from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("services/", views.services, name="services"),
    path("projects/", views.projects, name="projects"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("consultation/", views.consultation, name="consultation"),
    path("contact/send/", views.contact_send, name="contact_send"),
    # OTP verification (email or phone)
    path("otp/send/", views.otp_send, name="otp_send"),
    path("otp/verify/", views.otp_verify, name="otp_verify"),
]
