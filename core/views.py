import json

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from . import otp
from .forms import ConsultationForm, ContactForm
from .models import Project

TESTIMONIALS = [
    {
        "name": "Priya Sharma",
        "role": "Villa Construction – Bangalore",
        "avatar": "avatars/priya.jpg",
        "text": "The pricing was transparent and there were no hidden charges. The project was completed on time and the finishing quality was excellent.",
    },
    {
        "name": "Arjun Mehta",
        "role": "Commercial Office Space – Hyderabad",
        "avatar": "avatars/arjun.jpg",
        "text": "Their team handled everything from design to approvals. Professional engineers and smooth execution made the entire process stress-free.",
    },
    {
        "name": "Karthik Iyer",
        "role": "Residential Construction – Chennai",
        "avatar": "avatars/karthik.jpg",
        "text": "The real-time tracking feature was very helpful. We could monitor progress anytime. Highly recommended construction partner.",
    },
    {
        "name": "Arjun Mehta",
        "role": "Commercial Office Space – Hyderabad",
        "avatar": "avatars/arjun2.jpg",
        "text": "Their team handled everything from design to approvals. Professional engineers and smooth execution made the entire process stress-free.",
    },
]

STATS = [
    ("500+", "Happy Clients"),
    ("1,200+", "Projects Completed"),
    ("98.5%", "Satisfaction Rate"),
    ("24/7", "Support Available"),
]

SERVICE_CARDS = [
    {
        "slug": "residential",
        "title": "Residential Construction",
        "img": "services/c1.png",
        "text": "Custom-built homes with quality materials and timely delivery.",
    },
    {
        "slug": "commercial",
        "title": "Commercial Construction",
        "img": "services/c2.png",
        "text": "Modern and durable spaces designed for business growth.",
    },
    {
        "slug": "maintenance",
        "title": "Maintenance Services",
        "img": "services/c3.png",
        "text": "Complete repair and upkeep solutions for your property.",
    },
    {
        "slug": "interior",
        "title": "Interior Planning & Designing",
        "img": "services/c4.png",
        "text": "Smart, stylish interiors tailored to your lifestyle.",
    },
    {
        "slug": "renovation",
        "title": "Renovation & Remodeling",
        "img": "services/c5.png",
        "text": "Upgrade old spaces into modern, functional designs.",
    },
    {
        "slug": "architectural",
        "title": "Architectural Plans",
        "img": "services/c6.png",
        "text": "Accurate blueprints and approval-ready designs.",
    },
]

SERVICE_DETAILS = [
    {
        "slug": "residential",
        "title": "Residential Construction",
        "sub": "Building Homes That Last Generations",
        "desc": "From independent villas to gated-community homes, we build custom residences with quality materials and timely handover.",
        "offers": [
            "Independent houses & villas",
            "Duplex and row houses",
            "Apartment & gated community projects",
            "Premium materials with quality checks",
            "Transparent pricing & timely handover",
        ],
        "cta": "Build Your Home",
        "img": "services/c1.png",
        "flip": True,
    },
    {
        "slug": "commercial",
        "title": "Commercial Construction",
        "sub": "Smart Infrastructure for Growing Businesses",
        "desc": "From office buildings to retail spaces and warehouses, we construct durable and scalable commercial structures.",
        "offers": [
            "Office complexes",
            "Retail & showroom spaces",
            "Industrial buildings",
            "Structural steel construction",
            "Compliance & safety approvals",
            "Project timeline management",
        ],
        "cta": "Discuss Your Project",
        "img": "services/c2.png",
        "flip": False,
    },
    {
        "slug": "maintenance",
        "title": "Maintenance Services",
        "sub": "Protecting Your Investment",
        "desc": "We provide ongoing maintenance solutions to keep your property safe, functional, and efficient.",
        "offers": [
            "Electrical & plumbing repairs",
            "Structural inspections",
            "Waterproofing solutions",
            "Annual Maintenance Contracts (AMC)",
            "Emergency repair support",
        ],
        "cta": "Request Maintenance",
        "img": "services/c3.png",
        "flip": True,
    },
    {
        "slug": "interior",
        "title": "Interior Planning & Designing",
        "sub": "Designed for Comfort & Functionality",
        "desc": "Our interior experts transform empty spaces into beautiful, functional environments tailored to your lifestyle or business needs.",
        "offers": [
            "3D interior visualization",
            "Modular kitchen & wardrobe design",
            "False ceiling & lighting design",
            "Space optimization planning",
            "Material & finish selection",
        ],
        "cta": "Start Designing",
        "img": "services/c4.png",
        "flip": False,
    },
    {
        "slug": "renovation",
        "title": "Renovation & Remodeling",
        "sub": "Revive, Redesign, Reimagine",
        "desc": "Upgrade your existing property with modern layouts, structural enhancements, and fresh aesthetics.",
        "offers": [
            "Structural strengthening",
            "Layout modifications",
            "Interior remodeling",
            "Budget-friendly renovation plans",
        ],
        "cta": "Plan Your Renovation",
        "img": "services/c5.png",
        "flip": True,
    },
    {
        "slug": "architectural",
        "title": "Architectural Plans & Approvals",
        "sub": "Precision Planning for Perfect Execution",
        "desc": "Our architects create detailed technical drawings and handle required approvals to ensure smooth project execution.",
        "offers": [
            "Architectural blueprints",
            "Structural drawings",
            "3D elevation designs",
            "Vastu planning (optional)",
            "Government approvals & documentation",
        ],
        "cta": "Get Architectural Plan",
        "img": "services/c6.png",
        "flip": False,
    },
]

STEPS = [
    {
        "n": 1,
        "title": "Technical Consultation",
        "img": "steps/step1.jpg",
        "text": "Share your vision for your dream home with our experienced architects. Leveraging advanced technology and extensive design & construction expertise, we provide tailored solutions that meet your specific requirements and budget, transforming your vision into a reality.",
    },
    {
        "n": 2,
        "title": "Booking",
        "img": "steps/step2.jpg",
        "text": "Review the scope, timeline and cost estimate, then confirm your booking with a simple and transparent agreement. A small token amount reserves your project slot and your dedicated design team.",
    },
    {
        "n": 3,
        "title": "Design and Planning",
        "img": "steps/step3.jpg",
        "text": "Collaborate with our highly skilled architects to design your home that reflects your personal style and functional needs. Our design process incorporates the latest technology to develop precise architectural plans, which are then handed over to our experienced Civil Engineers for Structural and MEP Drawings. Upon approval of these plans, Our AI seamlessly schedules the project and transitions it to the construction phase.",
    },
    {
        "n": 4,
        "title": "Home Construction",
        "img": "steps/step4.jpg",
        "text": "Experience the construction of your dream home with our skilled team, utilizing state-of-the-art technology to ensure the highest standards of quality and safety. Benefit from continuous inspections with over 440+ quality checks, and stay informed with regular updates through your real-time construction project dashboard.",
    },
    {
        "n": 5,
        "title": "Move-in",
        "img": "steps/step5.jpg",
        "text": "Move into your new home with a 10-year structural warranty. Our commitment to quality and customer satisfaction continues even after project completion. Post-construction, our experienced team is available for any service and maintenance needs. Additionally, you can opt for our advanced maintenance package to ensure long-term durability and peace of mind.",
    },
]

WHY = [
    (
        "shield",
        "Guaranteed Price Protection",
        "No hidden costs. No surprises. Transparent and detailed quotations before project start.",
    ),
    (
        "check",
        "440+ Quality Checks",
        "Every stage of construction undergoes strict quality inspection.",
    ),
    (
        "clock",
        "Timely Delivery",
        "We follow structured planning and milestone tracking to ensure on-time completion",
    ),
    (
        "card",
        "Payment in Stages",
        "Pay in flexible construction-linked stages for financial convenience.",
    ),
    (
        "signal",
        "24/7 Real-Time Tracking",
        "Monitor your project progress digitally from anywhere.",
    ),
]

BANKS = ["sbi", "bajaj", "basic", "godrej", "hdfc", "housing"]

VALUES = [
    (
        "icons/integrity.png",
        "Integrity",
        "We maintain complete transparency in pricing, communication, and project execution to build lasting trust.",
    ),
    (
        "icons/quality.jpg",
        "Quality",
        "Strict quality checks and premium materials ensure every structure is strong, safe, and durable.",
    ),
    (
        "icons/commitment.png",
        "Commitment",
        "We are dedicated to delivering projects on time while maintaining the highest construction standards.",
    ),
    (
        "icons/customer-focus.png",
        "Customer Focus",
        "We design and build every project around our client’s vision, needs, and long-term satisfaction.",
    ),
]

TEAM = [
    ("team/team1.png", "Robert Anderson", "Chief Executive Officer"),
    ("team/team2.png", "Jennifer Martinez", "Head of Design"),
    ("team/team3.png", "Michael Thompson", "Project Manager"),
    ("team/team4.png", "Sarah Williams", "Head of Design"),
]


def home(request):
    return render(
        request,
        "home.html",
        {
            "services": SERVICE_CARDS,
            "why": WHY,
            "steps": STEPS,
            "testimonials": TESTIMONIALS,
            "stats": STATS,
            "banks": BANKS,
            "active": "home",
        },
    )


def services(request):
    return render(
        request, "services.html", {"details": SERVICE_DETAILS, "active": "services"}
    )


def projects(request):
    return render(
        request,
        "projects.html",
        {"projects": Project.objects.all(), "active": "projects"},
    )


def about(request):
    return render(
        request,
        "about.html",
        {
            "stats": STATS,
            "values": VALUES,
            "team": TEAM,
            "active": "about",
        },
    )


def contact(request):
    return render(request, "contact.html", {"active": "contact"})


def _errors(form):
    return {field: errs[0] for field, errs in form.errors.items()}


def _json_body(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _otp_gate(request, phone, email):
    """Make sure the customer verified the phone OR email they chose.

    Returns (channel, errors). `errors` is empty when the form may be saved.
    """
    if not settings.OTP_REQUIRED:
        return "", {}
    channel = request.POST.get("verify_channel", "phone")
    if channel not in otp.CHANNELS:
        channel = "phone"
    target = otp.normalize(channel, phone if channel == "phone" else email)
    if not target:
        label = "a valid email address" if channel == "email" else "a valid phone number"
        return channel, {channel: f"Enter {label} and verify it with an OTP."}
    if not otp.is_verified(request, channel, target):
        return channel, {
            "otp": "Please verify your phone number or email with the OTP before submitting."
        }
    return channel, {}


def _save_with_otp(request, form, redirect_name, success_message):
    ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"
    if form.is_valid():
        channel, errors = _otp_gate(
            request, form.cleaned_data.get("phone"), form.cleaned_data.get("email")
        )
        if not errors:
            obj = form.save(commit=False)
            obj.verified_via = channel
            obj.save()
            otp.consume(request)
            if ajax:
                return JsonResponse({"ok": True, "message": success_message})
            return redirect(redirect_name)
    else:
        errors = _errors(form)
    if ajax:
        return JsonResponse({"ok": False, "errors": errors}, status=400)
    return redirect(redirect_name)


@require_POST
def consultation(request):
    return _save_with_otp(
        request,
        ConsultationForm(request.POST),
        "home",
        "Thank you! Our expert will call you shortly.",
    )


@require_POST
def contact_send(request):
    return _save_with_otp(
        request,
        ContactForm(request.POST),
        "contact",
        "Thank you! Your message has been sent. We will get back to you soon.",
    )


@require_POST
def otp_send(request):
    data = _json_body(request)
    channel = data.get("channel")
    if channel not in otp.CHANNELS:
        return JsonResponse({"ok": False, "error": "Choose phone or email."}, status=400)
    try:
        result = otp.send_otp(request, channel, data.get("target"))
    except otp.OTPError as e:
        return JsonResponse(
            {"ok": False, "error": e.message, "retry_after": e.retry_after},
            status=e.status,
        )
    how = "by SMS to" if channel == "phone" else "to"
    return JsonResponse(
        {
            "ok": True,
            "message": f"OTP sent {how} {result['masked']}.",
            "cooldown": result["cooldown"],
            "dev_otp": result["dev_otp"],
        }
    )


@require_POST
def otp_verify(request):
    data = _json_body(request)
    try:
        channel = otp.verify_otp(request, data.get("code"))
    except otp.OTPError as e:
        return JsonResponse({"ok": False, "error": e.message}, status=e.status)
    return JsonResponse({"ok": True, "channel": channel})
