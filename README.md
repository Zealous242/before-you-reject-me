# Before You Reject Me

A short, accessible web experience that helps employers pause, learn and challenge
their assumptions before rejecting a blind or partially sighted job applicant.

Hackathon prototype built with Django, Bootstrap 5 and vanilla JavaScript.

## User roles

| Role | Who they are | Account needed? | What they can do | What they can't do | Main pages |
|---|---|---|---|---|---|
| **Employer / recruiter** | The person a job seeker sends their link to. Often busy, nervous or unfamiliar with sight loss. | **No**, never | Follow the guided journey, read answers to common concerns, watch the "people at work" films, ask the AI guide by typing or voice (20 questions per 10 minutes), see next steps, write a private action plan | See any job seeker's details or account; change any content | `/r/<slug>/`, `/`, `/concerns/`, `/fair-recruitment/`, `/next-steps/`, `/final-reflection/`, `/assistant/` |
| **Job seeker (no account)** | A blind or partially sighted candidate who wants a link to share, without signing up | No | Choose a guide and create a shareable link; preview what the employer sees; use everything an employer can | Find their links again later (they aren't saved anywhere for them); delete a link | `/create-link/` |
| **Job seeker (with account)** | A candidate who has registered with an email address and password | Yes (email + password only) | Everything above, plus: links they create are saved to "Your links", where they can copy, preview and delete them; choose a profile picture (a letter, an icon or their own photo) and its background colour; change their email address and password; delete their account and all its links | See whether an employer opened a link (employers should choose whether the candidate is told); see other people's links; use the admin | `/accounts/register/`, `/accounts/sign-in/`, `/accounts/my-links/`, `/accounts/settings/`, `/accounts/delete/` |
| **Administrator** | A team member managing the prototype, created with `python manage.py createsuperuser` | Yes (superuser) | Use the Django admin to edit concerns, knowledge snippets, resources and guides (which also changes what the AI guide knows), and view or remove candidate links and user accounts | — | `/admin/` |

## Getting started

How to run the app on your own machine. The commands are for Windows PowerShell, run from the
project folder; see [Mac or Linux](#mac-or-linux) for the differences.

### 1. Install the prerequisites

- **Python 3.12** from [python.org](https://www.python.org/downloads/). During installation, tick
  "Add python.exe to PATH".
- **Git** from [git-scm.com](https://git-scm.com/).
- **Access to this repository**: if it's private, ask the owner to add you as a collaborator on GitHub.

### 2. Get the code

```powershell
git clone https://github.com/Zealous242/before-you-reject-me.git
cd before-you-reject-me
```

### 3. Create a virtual environment and install the packages

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Running `.venv\Scripts\python` directly means you don't need to activate the environment, which
avoids PowerShell's "running scripts is disabled" error on new machines.

### 4. Create your `.env` file

```powershell
Copy-Item .env.example .env
```

Open `.env` in a text editor and fill it in:

| Setting | What to put |
|---|---|
| `DJANGO_SECRET_KEY` | A new random key **of your own**. Generate one with the command below and paste it in. |
| `DATABASE_URL` | **Leave blank** to use your own private SQLite database (recommended). Or paste the team's Neon connection string to share the team database, which the **live site also uses**. |
| `AI_PROVIDER` | `mock` works without an API key. See [AI assistant](#ai-assistant) to use Claude. |
| `TEST_USER_PASSWORD` | Only needed for the [test accounts](#test-accounts). Get it from the team privately. |

```powershell
.venv\Scripts\python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

**Everyone uses a different secret key**, so don't copy someone else's. Django uses the key to sign
things inside one running copy of the app, such as the cookie that keeps you signed in and the CSRF
tokens on forms. Your copy only needs to agree with itself, so its key doesn't have to match anyone
else's.

- **Accounts still work with different keys.** Passwords are stored as hashes that don't use the
  secret key, so if you share the team's Neon database you can sign in to the same accounts as everyone else.
- **Separate keys are safer.** If one person's `.env` leaks, only their local copy is affected. For
  the same reason, the live site on Heroku has its own key.
- **Changing your key** just signs you out of your local copy. Nothing is lost.

Leave `DJANGO_DEBUG` commented out: debug mode turns on automatically when a `.env` file exists.
**Never commit `.env`** (it's already in `.gitignore`) and never share its values in chat or on GitHub.

### 5. Set up the database

Skip this step if you're using the team's Neon database: it's already set up.

```powershell
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py loaddata content
```

Optional extras:

```powershell
.venv\Scripts\python manage.py create_test_users   # the 7 test accounts (needs TEST_USER_PASSWORD)
.venv\Scripts\python manage.py createsuperuser     # an admin login for /admin/
```

### 6. Run the app

```powershell
.venv\Scripts\python manage.py runserver 8001
```

Open http://localhost:8001. Any free port works if 8001 is already in use (e.g. `runserver 8003`).

To check everything works, run the tests:

```powershell
.venv\Scripts\python manage.py test
```

### Updating to the latest code

```powershell
git pull
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py loaddata content
```

Then restart the server (Ctrl+C, then `runserver` again).

### Common problems

| Problem | Fix |
|---|---|
| `python` is not recognised | Python isn't on PATH. Reinstall with "Add python.exe to PATH" ticked, or use `py` instead of `python`. |
| "… is not a registered tag library" after pulling new code | Restart the server. Django's auto-reload doesn't notice brand-new files in new folders. |
| Windows Application Control blocks a database driver DLL | The project uses `psycopg2-binary` because the newer `psycopg` was blocked; keep it that way. If it's blocked too, leave `DATABASE_URL` blank (SQLite needs no driver). |
| "That port is already in use" | Run on another port, e.g. `runserver 8003`. |
| Pages look unstyled or old styles show | Press Ctrl+F5 to reload without the browser cache (the development server doesn't version file names). |

### Mac or Linux

The steps are the same, except:

- use `python3 -m venv .venv` to create the environment,
- use `.venv/bin/python` instead of `.venv\Scripts\python`,
- use `cp .env.example .env` instead of `Copy-Item`.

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

### Employer journey (no sign-in)

| URL | Page | Notes |
|---|---|---|
| `/r/<slug>/` | A job seeker's shareable link | Remembers their chosen guide for the visit, then opens the welcome screen |
| `/` | Welcome screen (step 1 of 5) | Introduces the guide |
| `/concerns/` | Common questions (step 2) | Six employer concerns as cards that open their answers in place, with "Ask the guide about this" |
| `/concerns/<slug>/` | One answer | "Read more", people-at-work films where relevant, next/back navigation |
| `/fair-recruitment/` | Fair recruitment (step 3) | Key message, an optional three-question reflection with feedback, employers' responsibilities |
| `/next-steps/` | What happens next (step 4) | Four practical action cards, a recruitment checklist, people-at-work films, learn-more links |
| `/final-reflection/` | Final reflection (step 5) | Optional reflection questions and a personal action plan (print or download; kept in the browser tab only), a journey summary |
| `/assistant/` | Ask the guide | Full-page AI chat with optional voice (also a floating panel on every other page) |

### Job seekers

| URL | Page | Sign-in |
|---|---|---|
| `/create-link/` | Choose a guide and create a shareable link | Optional (signed-in links are saved to "Your links") |
| `/create-link/<slug>/` | Your link is ready: copy it, example wording, preview | Optional |
| `/accounts/register/` | Create an account (email + password) | — |
| `/accounts/sign-in/` | Sign in | — |
| `/accounts/sign-out/` | Sign out (POST only, from the header button) | Required |
| `/accounts/my-links/` | Your links: copy, preview, delete | Required |
| `/accounts/my-links/<slug>/delete/` | Confirm deleting one of your links | Required (owner only) |
| `/accounts/settings/` | Account settings: profile picture (letter, icon or photo, with a background colour), email address, password, sign out | Required |
| `/accounts/settings/photo.webp` | Your uploaded profile photo (stored in the database, only ever shown to you) | Required (own photo only) |
| `/accounts/delete/` | Delete your account and links (password confirmation) | Required |

### Behind the scenes

| URL | What it is | Access |
|---|---|---|
| `/assistant/chat/` | JSON endpoint the chat calls (POST only, CSRF-protected, rate-limited) | Anyone, via the chat |
| `/admin/` | Django admin: content, guides, resources, links and accounts | Administrators (superuser) |

## Self-hosted files

Everything the pages need is served by the site itself, so it works without internet access
(apart from the optional Claude API):

- **Bootstrap 5.3.3** in `static/vendor/bootstrap-5.3.3/` (MIT). Verified against the official
  integrity hashes; see the README there.
- **Atkinson Hyperlegible**, the site's font, in `static/fonts/atkinson-hyperlegible/`. Designed by the
  Braille Institute for readers with low vision; SIL Open Font License (licence file included).
- **Nunito Sans** (bold and extra bold), the homepage heading font, in `static/fonts/nunito-sans/`.
  From Fontsource (`@fontsource/nunito-sans` 5.3.0); SIL Open Font License (licence file included).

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
| `jobseeker2@example.com` | Job seeker | One link, guide: Fern |
| `jobseeker3@example.com` | Job seeker | One link, guide: Bolt |
| `jobseeker4@example.com` | Job seeker | One link, guide: Hattie |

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
