# Before You Reject Me

A short, accessible web experience that helps employers pause, learn and challenge
their assumptions before rejecting a blind or partially sighted job applicant.

Hackathon prototype built with Django, Bootstrap 5 and vanilla JavaScript.

## User roles

| Role | Who they are | Account needed? | What they can do | What they can't do | Main pages |
|---|---|---|---|---|---|
| **Employer / recruiter** | The person a job seeker sends their link to. Often busy, nervous or unfamiliar with sight loss. | **No**, never | Follow the guided journey, read answers to common concerns, watch the "people at work" films, ask the AI guide by typing or voice (20 questions per 10 minutes), see next steps | See any job seeker's details or account; change any content | `/r/<slug>/`, `/`, `/concerns/`, `/fair-recruitment/`, `/next-steps/`, `/assistant/` |
| **Job seeker (no account)** | A blind or partially sighted candidate who wants a link to share, without signing up | No | Choose a guide and create a shareable link; preview what the employer sees; use everything an employer can | Find their links again later (they aren't saved anywhere for them); delete a link | `/create-link/` |
| **Job seeker (with account)** | A candidate who has registered with an email address and password | Yes (email + password only) | Everything above, plus: links they create are saved to "Your links", where they can copy, preview and delete them; delete their account and all its links | See whether an employer opened a link (employers should choose whether the candidate is told); see other people's links; use the admin | `/accounts/register/`, `/accounts/sign-in/`, `/accounts/my-links/`, `/accounts/delete/` |
| **Administrator** | A team member managing the prototype, created with `python manage.py createsuperuser` | Yes (superuser) | Use the Django admin to edit concerns, knowledge snippets, resources and guides (which also changes what the AI guide knows), and view or remove candidate links and user accounts | — | `/admin/` |

## Setup (Windows / PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env      # then set DJANGO_SECRET_KEY
python manage.py migrate
python manage.py loaddata content
python manage.py runserver 8001
```

Open http://localhost:8001. Admin: `python manage.py createsuperuser`, then http://localhost:8001/admin/.

## Project layout

| Path | Purpose |
|---|---|
| `config/` | Django settings (reads `.env`) and root URLs |
| `core/` | Employer journey: models for concerns, knowledge snippets, guide characters and candidate links |
| `core/fixtures/content.json` | Approved educational content (single source of truth, also used by the AI) |
| `assistant/` | AI chat assistant (Stage 4) |
| `templates/` | `base.html`, shared `partials/`, page templates |
| `static/` | `css/styles.css` (blue theme), `js/`, `images/guides/` |

## Pages

| URL | Page |
|---|---|
| `/` | Welcome screen with the guide |
| `/r/<slug>/` | Candidate's shareable link (sets their chosen guide) |
| `/concerns/` | Common employer questions |
| `/concerns/<slug>/` | One answer |
| `/fair-recruitment/` | Fair recruitment reminder |
| `/next-steps/` | What happens next |
| `/assistant/` | Ask the guide (AI) |

## Editing content

Edit in Django admin, or edit `core/fixtures/content.json` and re-run
`python manage.py loaddata content`. Only use facts from approved sources —
no invented statistics, legal claims or funding amounts.

## Database

By default the app uses a local SQLite file. To use the shared Neon PostgreSQL
database instead, set `DATABASE_URL` in `.env` to its connection string
(ask the team for it — never commit it). The app connects over SSL.

The driver is `psycopg2-binary`: on this Windows setup, Application Control
blocks the newer `psycopg` binary, so don't swap it back.

## AI assistant

The "Ask the guide" chat (floating button on every page, or `/assistant/`) sends questions to
`POST /assistant/chat/`. Answers are grounded in the same approved content the site shows
(`assistant/prompts.py`), and the assistant won't make hiring decisions or give legal advice.

| Setting (`.env` / Heroku config var) | Meaning |
|---|---|
| `AI_PROVIDER=mock` | Default. Answers straight from approved content, offline, no key needed ("Demo mode"). |
| `AI_PROVIDER=anthropic` + `ANTHROPIC_API_KEY=...` | Uses Claude via the Anthropic API, from the server only. |
| `AI_MODEL` | Claude model ID, default `claude-opus-5-5`. `claude-haiku-5-5` is much cheaper. |

The conversation is kept in the browser's `sessionStorage` (cleared when the tab closes);
nothing about the chat is stored on the server. Each visitor can ask 20 questions per 10 minutes.

### Voice (optional)

`static/js/voice.js` adds voice to the chat using the browser's built-in Web Speech API, with no
extra keys or server code:

- **Speech to text** (`SpeechRecognition`): "Start speaking" / "Stop listening". It explains what will
  happen before the first use, listens for one question only (never in the background) and sends it
  like a typed question. Works in Chrome, Edge and Safari; in Chrome and Edge the audio is processed by
  the browser's online speech service. Hidden in browsers without support (e.g. Firefox).
- **Text to speech** (`speechSynthesis`): "Read answers aloud" (off by default, as it would talk over
  screen readers), plus Play / Pause / Replay / Stop.

Everything works without voice. Test with a real microphone in Chrome or Edge.

## Accounts (job seekers only)

Job seekers can create an account to keep track of their links (`/accounts/register/`,
`/accounts/sign-in/`, `/accounts/my-links/`). **Employers never need an account.**

- Only an email address (used to sign in) and a password are stored, using Django's built-in,
  hashed password storage and password validators.
- Links created while signed in are saved to the account; links can still be created without one.
- Sign-out is a POST button; deleting a link or the account asks for confirmation, and deleting the
  account (password required) also deletes its links.
- After 5 failed sign-ins per IP address or email, sign-in is paused for 15 minutes
  (`LOGIN_MAX_FAILURES`, `LOGIN_LOCKOUT_SECONDS`).
- "Your links" deliberately doesn't show whether an employer opened a link: the brief says employers
  should choose whether the candidate is told.
- There's no "forgot password" yet: it needs an email service to be configured.

### Test accounts

`python manage.py create_test_users` creates (or updates) these accounts in whichever database
`.env` points to. They all use the password in `TEST_USER_PASSWORD` in your `.env` (never committed).

| Email | Role (Django group) | Notes |
|---|---|---|
| `employer1@example.com` | Employer | No links. Employers don't need accounts, so this account has no employer-only features yet |
| `employer2@example.com` | Employer | As above |
| `employer3@example.com` | Employer | As above |
| `jobseeker1@example.com` | Job seeker | One link, guide: Olly |
| `jobseeker2@example.com` | Job seeker | One link, guide: Fern the Fox |
| `jobseeker3@example.com` | Job seeker | One link, guide: Bolt the Robot |
| `jobseeker4@example.com` | Job seeker | One link, guide: Hattie the Hedgehog |

None of them can use the admin. Remove them all (with their links) with
`python manage.py create_test_users --delete`, e.g. before a public demo.

## Debug mode

`DEBUG` is set automatically in `config/settings.py`:

- **Local** (a `.env` file exists): debug **on**.
- **Heroku** (the `DYNO` variable is set): debug **always off**, even if `DJANGO_DEBUG` is set.
- **Anything else** (e.g. the Heroku build step): debug **off**.

To try production mode locally, add `DJANGO_DEBUG=False` to `.env`.

## Deploying to Heroku

The `Procfile` runs gunicorn and applies migrations on each release; WhiteNoise serves static files.
Set these config vars on the Heroku app (no need to set `DJANGO_DEBUG`):

| Key | Value |
|---|---|
| `DJANGO_SECRET_KEY` | a new random key |
| `DJANGO_ALLOWED_HOSTS` | the app's domain, e.g. `my-app-1a2b3c.herokuapp.com` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://` + the app's domain |
| `DATABASE_URL` | the Neon connection string |
| `AI_PROVIDER` | `mock` (or `anthropic` plus `ANTHROPIC_API_KEY`) |

Don't add the Heroku Postgres add-on: it would replace `DATABASE_URL`.

## Secrets

API keys live only in `.env` (git-ignored). They are never sent to the browser.
