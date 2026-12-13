import json

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import ConsultationRequest, ContactMessage

AJAX = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
LOCMEM = "django.core.mail.backends.locmem.EmailBackend"


# Django's test runner forces DEBUG=False, so switch it on to exercise the dev-echo path.
@override_settings(DEBUG=True, EMAIL_BACKEND=LOCMEM, SMS_BACKEND="console", OTP_DEV_ECHO=True)
class OtpFlowTests(TestCase):
    def setUp(self):
        cache.clear()

    # helpers
    def send(self, channel, target):
        return self.client.post(
            reverse("otp_send"),
            json.dumps({"channel": channel, "target": target}),
            content_type="application/json",
        )

    def verify(self, code):
        return self.client.post(
            reverse("otp_verify"), json.dumps({"code": code}), content_type="application/json"
        )

    def contact_payload(self, **extra):
        data = {
            "name": "Deepika",
            "email": "deepika@example.com",
            "phone": "9876543210",
            "project_type": "residential",
            "location": "Chennai",
            "message": "Hello",
            "verify_channel": "email",
        }
        data.update(extra)
        return data

    def post_contact(self, **extra):
        return self.client.post(reverse("contact_send"), self.contact_payload(**extra), **AJAX)

    # --- sending
    def test_email_otp_is_emailed_and_echoed_in_dev(self):
        r = self.send("email", "Deepika@Example.com")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body["ok"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(body["dev_otp"], mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].to, ["deepika@example.com"])
        self.assertNotIn("deepika", body["message"])  # masked

    def test_phone_otp_via_console_sms(self):
        r = self.send("phone", "+91 98765-43210")
        self.assertTrue(r.json()["ok"])
        self.assertEqual(len(r.json()["dev_otp"]), 6)
        self.assertIn("******3210", r.json()["message"])

    @override_settings(DEBUG=False)
    def test_otp_is_never_echoed_outside_debug(self):
        self.assertIsNone(self.send("email", "a@b.com").json()["dev_otp"])

    def test_invalid_targets_rejected(self):
        self.assertEqual(self.send("phone", "12345").status_code, 400)
        self.assertEqual(self.send("email", "not-an-email").status_code, 400)
        self.assertEqual(self.send("fax", "x").status_code, 400)

    def test_resend_cooldown(self):
        self.send("email", "a@b.com")
        r = self.send("email", "a@b.com")
        self.assertEqual(r.status_code, 429)
        self.assertGreater(r.json()["retry_after"], 0)

    # --- verifying
    def test_wrong_then_right_code(self):
        code = self.send("email", "a@b.com").json()["dev_otp"]
        wrong = "000000" if code != "000000" else "111111"
        r = self.verify(wrong)
        self.assertEqual(r.status_code, 400)
        self.assertIn("attempt", r.json()["error"])
        self.assertTrue(self.verify(code).json()["ok"])

    def test_attempt_limit_blocks_correct_code(self):
        code = self.send("email", "a@b.com").json()["dev_otp"]
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            self.verify(wrong)
        self.assertEqual(self.verify(code).status_code, 400)

    def test_expired_code(self):
        code = self.send("email", "a@b.com").json()["dev_otp"]
        session = self.client.session
        session["bp_otp"]["expires"] = 0
        session.save()
        r = self.verify(code)
        self.assertEqual(r.status_code, 400)
        self.assertIn("expired", r.json()["error"])

    def test_verify_without_sending(self):
        self.assertEqual(self.verify("123456").status_code, 400)

    # --- form gate
    def test_contact_form_blocked_without_otp(self):
        r = self.post_contact()
        self.assertEqual(r.status_code, 400)
        self.assertIn("otp", r.json()["errors"])
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_contact_form_saved_after_email_otp(self):
        code = self.send("email", "deepika@example.com").json()["dev_otp"]
        self.verify(code)
        r = self.post_contact()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(ContactMessage.objects.get().verified_via, "email")

    def test_contact_form_saved_after_phone_otp(self):
        code = self.send("phone", "9876543210").json()["dev_otp"]
        self.verify(code)
        r = self.post_contact(verify_channel="phone")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(ContactMessage.objects.get().verified_via, "phone")

    def test_verification_is_tied_to_the_exact_contact(self):
        code = self.send("email", "deepika@example.com").json()["dev_otp"]
        self.verify(code)
        r = self.post_contact(email="someone-else@example.com")
        self.assertEqual(r.status_code, 400)
        self.assertIn("otp", r.json()["errors"])

    def test_phone_verification_cannot_pass_for_email(self):
        code = self.send("phone", "9876543210").json()["dev_otp"]
        self.verify(code)
        r = self.post_contact(verify_channel="email")
        self.assertEqual(r.status_code, 400)

    def test_verification_is_single_use(self):
        code = self.send("email", "deepika@example.com").json()["dev_otp"]
        self.verify(code)
        self.assertEqual(self.post_contact().status_code, 200)
        self.assertEqual(self.post_contact().status_code, 400)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_consultation_form_with_phone_otp(self):
        code = self.send("phone", "9876543210").json()["dev_otp"]
        self.verify(code)
        r = self.client.post(
            reverse("consultation"),
            {"name": "Ravi", "phone": "9876543210", "project_type": "interior",
             "location": "Madurai", "verify_channel": "phone"},
            **AJAX,
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(ConsultationRequest.objects.get().verified_via, "phone")

    def test_consultation_form_with_email_otp(self):
        code = self.send("email", "ravi@example.com").json()["dev_otp"]
        self.verify(code)
        r = self.client.post(
            reverse("consultation"),
            {"name": "Ravi", "phone": "9876543210", "email": "ravi@example.com",
             "project_type": "interior", "location": "Madurai", "verify_channel": "email"},
            **AJAX,
        )
        self.assertEqual(r.status_code, 200, r.content)
        saved = ConsultationRequest.objects.get()
        self.assertEqual((saved.verified_via, saved.email), ("email", "ravi@example.com"))

    def test_consultation_email_channel_needs_an_email(self):
        r = self.client.post(
            reverse("consultation"),
            {"name": "Ravi", "phone": "9876543210", "project_type": "interior",
             "location": "Madurai", "verify_channel": "email"},
            **AJAX,
        )
        self.assertEqual(r.status_code, 400)
        self.assertIn("email", r.json()["errors"])

    def test_field_validation_errors_still_reported(self):
        r = self.post_contact(phone="123", name="")
        self.assertEqual(r.status_code, 400)
        self.assertIn("phone", r.json()["errors"])
        self.assertIn("name", r.json()["errors"])

    @override_settings(OTP_REQUIRED=False)
    def test_otp_can_be_switched_off(self):
        self.assertEqual(self.post_contact().status_code, 200)


class PagesTests(TestCase):
    def test_every_page_loads(self):
        for name in ("home", "services", "projects", "about", "contact"):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, name)
            self.assertContains(r, 'id="chatPanel"')

    def test_forms_contain_otp_block(self):
        self.assertContains(self.client.get(reverse("home")), "data-otp")
        self.assertContains(self.client.get(reverse("contact")), "data-otp")

    def test_projects_filter_data_present(self):
        self.assertContains(self.client.get(reverse("projects")), "project-card")


class RenderDeploymentTests(TestCase):
    """Behaviour on the live (Render) site: DEBUG off, behind a proxy."""

    def setUp(self):
        cache.clear()

    def send(self, channel, target, **extra):
        return self.client.post(
            reverse("otp_send"),
            json.dumps({"channel": channel, "target": target}),
            content_type="application/json",
            **extra,
        )

    @override_settings(DEBUG=False, SMS_BACKEND="console")
    def test_phone_otp_is_not_faked_when_sms_cannot_be_delivered(self):
        r = self.send("phone", "9876543210")
        self.assertEqual(r.status_code, 503)
        self.assertFalse(r.json()["ok"])
        self.assertIn("Email", r.json()["error"])

    @override_settings(
        DEBUG=False, SMS_BACKEND="twilio",
        TWILIO_ACCOUNT_SID="AC1", TWILIO_AUTH_TOKEN="t", TWILIO_FROM_NUMBER="+10000000000",
    )
    def test_phone_otp_allowed_when_twilio_is_configured(self):
        from unittest.mock import patch

        with patch("core.otp.requests.post") as post:
            post.return_value.status_code = 201
            r = self.send("phone", "9876543210")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNone(r.json()["dev_otp"])

    @override_settings(DEBUG=False, EMAIL_BACKEND=LOCMEM, USE_X_FORWARDED_FOR=True)
    def test_each_visitor_gets_their_own_ip_limit_behind_the_proxy(self):
        # 25 different visitors share the proxy's REMOTE_ADDR but have their own forwarded IP.
        statuses = [
            self.send(
                "email", f"user{i}@example.com",
                REMOTE_ADDR="10.0.0.1", HTTP_X_FORWARDED_FOR=f"203.0.113.{i}, 10.0.0.1",
            ).status_code
            for i in range(25)
        ]
        self.assertEqual(set(statuses), {200})

    @override_settings(DEBUG=False, EMAIL_BACKEND=LOCMEM, USE_X_FORWARDED_FOR=False)
    def test_forwarded_header_ignored_when_not_behind_a_proxy(self):
        statuses = [
            self.send(
                "email", f"user{i}@example.com",
                REMOTE_ADDR="10.0.0.1", HTTP_X_FORWARDED_FOR=f"203.0.113.{i}",
            ).status_code
            for i in range(22)
        ]
        self.assertIn(429, statuses)  # spoofed headers do not dodge the per-IP limit


class EmailJSTests(TestCase):
    def setUp(self):
        cache.clear()

    @override_settings(
        DEBUG=False, EMAILJS_ENABLED=True, EMAILJS_SERVICE_ID="s", EMAILJS_TEMPLATE_ID="t",
        EMAILJS_PUBLIC_KEY="pub", EMAILJS_PRIVATE_KEY="priv",
    )
    def test_email_otp_goes_through_emailjs(self):
        from unittest.mock import patch

        with patch("core.otp.requests.post") as post:
            post.return_value.status_code = 200
            r = self.client.post(
                reverse("otp_send"),
                json.dumps({"channel": "email", "target": "a@b.com"}),
                content_type="application/json",
            )
        self.assertEqual(r.status_code, 200, r.content)
        sent = post.call_args.kwargs["json"]
        self.assertEqual(sent["template_params"]["to_email"], "a@b.com")
        self.assertEqual(len(sent["template_params"]["otp_code"]), 6)
        self.assertEqual(sent["accessToken"], "priv")
