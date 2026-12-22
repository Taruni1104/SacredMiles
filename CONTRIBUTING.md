# Contributing

## Local setup

Requirements:

- Node.js 20 or newer.
- Python 3.10 or newer.
- npm.

Install dependencies and start the development server:

```powershell
python -m pip install -r requirements.txt
npm install
npm run server
# In a second terminal:
npm run dev
```

Open `http://localhost:5173`. Flask serves the API on port `5000`.

No Redis server, database, API key, or external service is required for the
public catalogue, destination map, or three-day guest preview. Account, OTP,
saved-trip, offer, and curator flows require their documented MySQL and SMTP
configuration. Optional route and AI features require their server-only
providers. Redis is not required by the current local setup.

## Validation

Run the production build:

```powershell
npm run build
```

Run backend tests with:

```powershell
python -m unittest discover -s tests
```

Run the frontend production build with `npm run build`. Frontend lint/test
scripts are not currently configured, so add no claim that lint or a component
test suite passed unless tooling was run.

## Change guidelines

- Keep Flask data and itinerary rules in `app.py` unless a new service boundary
  is required.
- Reuse JSX components from `src/components/`.
- Preserve responsive behavior and keyboard-accessible controls.
- Do not commit `.env`, API keys, passwords, user data, or generated folders.
- Update `README.md` and `ARCHITECTURE.md` when runtime behavior changes.
- Keep external integrations behind explicit adapters with timeout and error
  handling.

## Suggested pull-request checklist

- [ ] The feature has a clear user-facing requirement.
- [ ] Loading, empty, error, and success states are handled.
- [ ] Keyboard and responsive behavior were checked.
- [ ] Any available lint/test command was run, or its absence was noted.
- [ ] `npm run build` was run.
- [ ] Documentation and `.env.example` were updated if configuration changed.
- [ ] No secrets or generated files are included.
