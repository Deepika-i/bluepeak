# BluePeak Infra & Constructions – Django Website

A responsive, five-page construction company website built with **Python, Django, HTML5, CSS3, JavaScript and SQLite**, recreated from the supplied Figma-prototype video and asset ZIP.

## Run on Windows (VS Code + PowerShell)

1. Install **Python 3.10 or newer** from python.org (tick *Add python.exe to PATH*).
2. Extract the ZIP, then in VS Code use **File → Open Folder…** and choose the `BluePeak_Django_Website` folder.
3. Open a terminal (**Terminal → New Terminal**, PowerShell) and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

4. Open **http://127.0.0.1:8000/** in your browser.

If PowerShell blocks the activate script, run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
(or just run `.\run.ps1`, which does all the steps above).

### View the saved form submissions
```powershell
python manage.py createsuperuser
python manage.py runserver
```
Then open http://127.0.0.1:8000/admin/ to see **Consultation requests**, **Contact messages** and the **Projects** list (editable).

## Setup for the AI chatbot and OTP
1. Copy `.env.example` to `.env` and paste your Gemini key (https://aistudio.google.com -> Get API key).
2. `python manage.py migrate` (adds the OTP columns to the form tables).
3. While developing, OTP codes are **printed in the terminal** and shown on the page ("Demo mode") - nothing needs configuring.
4. For real emails fill `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` (Gmail app password). For real SMS set `SMS_BACKEND=twilio` and the three `TWILIO_*` values. Once real delivery is configured the OTP is no longer shown on the page.
5. Run the automated tests with `python manage.py test`.

Chatbot knowledge (services, steps, strengths, contact details) is read from `core/views.py` and `core/context_processors.py`, so editing those updates the bot too. Prompt rules live in `chatbot/knowledge.py`.

## Pages
| URL | Page |
|---|---|
| `/` | Home |
| `/services/` | Services |
| `/projects/` | Projects (with category filter) |
| `/about/` | About |
| `/contact/` | Contact |

## Features
- Sticky header with active-link highlight, "Free Consultation" button, mobile hamburger menu
- Home: hero + "Talk to Our Expert" form, 6 service cards (corner brackets, blur + "View Details" hover), "Trusted by 500+" band, Why Choose Us (5 cards), VR section (tilting card + floating stat badges), 5-step How It Works timeline, 4-slide testimonial slider (arrows, dots, autoplay), auto-scrolling Banking Partners strip, CTA banner with curved edge, footer
- Services: 6 alternating service sections with hover frame and working buttons
- Projects: filter pills (All / Residential / Commercial / Interior / Renovation) driven by the `Project` database model
- About: stats cards, Our Story, Mission & Vision, Core Values, Team, CTA
- Contact: info cards, validated message form, map
- Floating **AI chatbot** (Google Gemini): answers questions about services, projects, pricing and contact in English and Tamil, remembers the conversation during the visit, shows "AI is typing..." and links to the right pages
- **OTP verification** on both forms: the customer chooses to verify by Phone (SMS) or Email before the form can be submitted
- Forms validate on the server (name, 10-digit Indian mobile number, email, project type) and save to SQLite; errors appear under each field, success shows a toast
- Scroll-reveal animations, hover effects, responsive layout for desktop / tablet / mobile
- Fonts (Oswald, Inter) are bundled locally – no internet needed

## Project structure
```
manage.py, requirements.txt, run.ps1
bluepeak/   settings.py, urls.py, wsgi.py, asgi.py
core/       models.py, views.py, forms.py, otp.py, urls.py, admin.py, tests.py, migrations/
chatbot/    views.py (API endpoint), gemini.py (Gemini client), knowledge.py (prompt), tests.py
templates/  base.html, home/services/projects/about/contact.html, partials/
static/     css/main.css, js/main.js, fonts/, images/
```

## Notes on the assets
Almost every image comes from your supplied ZIP (large PNGs were converted to JPG, AVIF to JPG, to keep the site small). A few images that were visible in the video but **not in the ZIP** were cropped from the video, so they are lower quality – replace the files with your originals if you have them (same file names):
- `static/images/steps/step3.jpg` – "Design and Planning" illustration
- `static/images/handshake.png` – yellow handshake in the "Trusted by 500+" band
- `static/images/story1.jpg`, `story2.jpg` – photos in About → Our Story
- `static/images/map.jpg` – map on the Contact page

Items the reference did not show or that looked like prototype mistakes, filled in with sensible content:
- **Services → Residential Construction** section was blank in the video; text written to match the others.
- **How It Works step 2 (Booking)** showed only the letter "e"; proper text added.
- **Projects**: the names of the last project (`Urban Heights Apartments`) and its size were not visible; the **Interior** filter has no projects in the reference, so it shows "No projects in this category yet". Edit/add projects in the admin.
- Testimonial 4 repeats Arjun Mehta (with a different photo) exactly as in the reference.
- The Contact page "Email Address" card keeps the shield icon shown in the reference.

Unused originals from your ZIP (house plan, pool house photo, alternate hero, user icon) are kept in `static/images/extra/`.
