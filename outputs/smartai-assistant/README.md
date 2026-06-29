# SmartAI Assistant

**Think Better. Learn Faster. Create Smarter.**

SmartAI Assistant is a Flask, SQLite, Firebase Authentication, and Gemini REST API based AI productivity workspace. It is intentionally designed as a productivity operating system rather than a chatbot clone: users can choose workspaces, preserve memory, search conversations, upload files, pin or favorite important work, export conversations, and continue previous thinking.

## Core Features

- Original responsive landing page with light/dark theme, animated workspace illustration, statistics, solutions, workflow, testimonials, FAQ, and dashboard preview.
- Firebase Authentication architecture for email login, signup, Google login, email verification, forgot password, persistent login, logout, and backend session sync.
- Local demo login for development when Firebase is not configured.
- Dashboard with quick action cards, productivity metrics, suggested tasks, recent conversations, and mobile drawer navigation.
- AI workspace experience for general chat, research, coding, resume, interview, writing, translation, and planning.
- Gemini service layer with hidden workspace prompts, conversation context, personalization, live-search context, and markdown/code/table rendering.
- SQLite database for users, conversations, messages, summaries, settings, favorites, and pinned chats.
- File upload pipeline for PDF, TXT, DOCX, CSV, PNG, JPG, and JPEG.
- Export conversations as Markdown or text.
- Modular route, service, model, template, static asset, upload, export, database, and log structure.

## Folder Structure

```text
smartai-assistant/
  app.py
  config.py
  database.py
  models.py
  requirements.txt
  README.md
  .env.example
  services/
  routes/
  templates/
  static/
  uploads/
  exports/
  database/
  logs/
  tests/
```

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python app.py
```

Open `http://127.0.0.1:5000`.

## Environment Variables

Copy `.env.example` to `.env` and replace placeholders:

- `GEMINI_API_KEY`: Your Gemini API key.
- `SECRET_KEY`: A random Flask secret.
- `DATABASE_URL`: Defaults to SQLite at `database/smartai.db`.
- `FIREBASE_API_KEY`, `FIREBASE_AUTH_DOMAIN`, `FIREBASE_PROJECT_ID`, `FIREBASE_STORAGE_BUCKET`, `FIREBASE_MESSAGING_SENDER_ID`, `FIREBASE_APP_ID`, `FIREBASE_MEASUREMENT_ID`: Firebase web app config.
- `FIREBASE_SERVICE_ACCOUNT_JSON`: Firebase Admin SDK service account JSON for verifying ID tokens on the Flask backend.

API keys and Firebase secrets are never hardcoded in the source code.

## Firebase Setup

1. Create a Firebase project.
2. Enable Email/Password and Google sign-in under Authentication.
3. Add a web app and copy its config values into `.env`.
4. Generate a service account JSON from Project Settings > Service Accounts.
5. Paste the JSON into `FIREBASE_SERVICE_ACCOUNT_JSON` as one environment variable value.

When Firebase is not configured, use **Use Local Demo** on the login page to explore the full app flow without credentials.

## Gemini Setup

1. Create a Gemini API key.
2. Set `GEMINI_API_KEY` in `.env`.
3. Restart Flask.

Without `GEMINI_API_KEY`, SmartAI returns a local preview response while still saving memory and exercising the complete UI/API flow.

## Deployment

### Render

1. Push this project to GitHub.
2. Create a Render Web Service.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add all `.env.example` values as Render environment variables.

### Railway

1. Create a Railway project from GitHub.
2. Add environment variables.
3. Set start command to `gunicorn app:app`.

### PythonAnywhere

1. Upload the project.
2. Create a virtual environment and install requirements.
3. Configure the WSGI file to import `app` from `wsgi.py`.
4. Add environment variables in the web app settings or a protected `.env`.

### Localhost

```bash
python app.py
```

## Testing

```bash
python -m unittest discover -s tests
```

## Production Notes

- Use HTTPS in production.
- Set a strong `SECRET_KEY`.
- Keep `.env` out of Git.
- Use a production database backup strategy.
- For larger scale, the service boundaries are ready for PostgreSQL, Redis, vector search, RAG, team workspaces, and subscription plans.
