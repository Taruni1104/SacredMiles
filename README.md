# SacredMiles — The Art of a Meaningful Journey

SacredMiles is a React and Flask prototype for discovering pilgrimage destinations
and previewing journeys across India. It provides a searchable destination
catalogue, public Leaflet destination map, and a clearly labeled illustrative
itinerary draft.

## Required frontend stack

- HTML through semantic JSX elements.
- React and JavaScript.
- Bootstrap 5 for responsive layout and interactive UI primitives.
- Custom CSS for SacredMiles branding and design tokens.
- Vite as the React development/build server.

The active pages use Bootstrap classes and custom CSS; they do not depend on
Tailwind CSS.

## Intermediate full-stack stack

- HTML through semantic React JSX.
- CSS and Bootstrap 5 for responsive layout.
- JavaScript and React for the frontend.
- Flask and Flask-CORS for the API.
- MySQL for accounts, OTPs, admin-published prices, and curator requests.
- Python and Flask for API endpoints and itinerary generation.

The public destination catalogue can run without MySQL; account, offer, and
trip-curator features require a configured MySQL database and SMTP service.

## Current capabilities

- Choose Pilgrimage Focused, Sightseeing & Culture, or Balanced Journey.
- Browse and search destinations by name, state, or type.
- Discover 35 source-reviewed written stories and 35 narrated MP3 stories, alongside 22 completed captioned documentary films (including a clearly labelled supplemental Braj regional film) using licensed genuine footage. Thirteen destinations currently have audio-only stories, with no simulated film presented as an actual recording. Each destination includes source notes and media download and attribution links. The older on-demand illustrative generator remains a legacy backend feature.
- Install SacredMiles as a progressive web app: use Chrome’s Install app/Add to Home screen or iOS Safari’s Share → Add to Home Screen. Public stories and the app shell work offline after caching; media, trip services and authenticated data require a connection. See [Stories and installable app](docs/SACREDMILES-STORIES-PWA.md).
- View destination markers and popups on a public India map.
- Search for a public Indian town, station, airport, or landmark as a starting
  point; the user explicitly submits the search and selects a result.
- Preview a three-day illustrative plan without an account; create a longer
  draft after logging in.
- Mark must-visit destinations, and see any requested days without an assigned
  catalogue destination rather than receiving generic filler days.
- Review a structured plan with origin, selected stops, legs, estimate status,
  freshness, and warnings.
- Request an aggregate Google Routes driving estimate when
  `GOOGLE_MAPS_SERVER_KEY` is configured; provider geometry is shown on the map
  only when returned.
- Browse the public map, or open the current plan's map from the planner.
  Without provider geometry, the connecting line is explicitly schematic.
- Log in to generate longer drafts, save trips locally, and maintain a
  destination bucket list.
- Generate an AI cultural story for a temple after logging in, when the
  server-only Radox API key is configured.
- View admin-published train, bus, and hotel price offers with a source and
  validity end time.
- Send a generated trip to the curator queue for manual follow-up.
- Bootstrap a trusted admin account from deployment-only environment settings.

Stop ordering starts from the user-selected origin and uses straight-line
distances as a simple heuristic. This is not route optimization or a feasibility
check. Plans do not calculate travel dates, opening hours, visit duration,
transport schedules, accommodation, costs, or a return journey. Requested days
without a selected destination remain unassigned. Plans are drafts, not
verified travel advice.

## Current limitations

This is not yet a production booking platform. Account records, OTPs, offers,
curator requests, saved trips, and bucket-list items use MySQL after the saved
journey migration is applied. The schema and API are implemented, but no
configured database was available to verify live persistence. Existing
browser-local saves can be explicitly imported from My journeys; they are not
silently treated as account-backed. The app does not book tickets, take
payments, or integrate live IRCTC, bus, or hotel inventory APIs. Admin-created
prices are manual quotes, not real-time provider prices. Google road-route data
requires a configured server key and is an estimate, not a day-wise schedule.
The separate optional AI-generated temple story feature is not a verified factual guide. The curated public destination stories distinguish historical evidence, tradition and narrative framing, and list their editorial sources; current visitor conditions must still be confirmed.
Trip details allow users to record actual expenses by currency and show exact
route-matched manual offers separately. No verified financial cost estimates
or currency conversion are currently provided.

Starting-place search uses the public OpenStreetMap Nominatim service by
explicit user submission; it is not autocomplete. Users should search for
public places and must not submit private addresses. Results are attributed to
OpenStreetMap contributors. The public service policy allows at most one
request per second per application. The current limiter enforces this per Flask
process and is intended for moderate, user-triggered traffic.
See the [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/).
Use a shared rate-limited proxy or a different/self-hosted provider before
scaling to multiple app workers or instances. Set `NOMINATIM_BASE_URL` to
switch to a compatible provider endpoint and `NOMINATIM_USER_AGENT` to identify
the application.

The complete architecture and planned service boundaries are documented in
[ARCHITECTURE.md](./ARCHITECTURE.md). Planned integrations are listed in
[docs/INTEGRATION-REQUIREMENTS.md](./docs/INTEGRATION-REQUIREMENTS.md).

## Requirements

- Node.js 20 or newer.
- npm.
- Python 3.10 or newer.

## Setup

Run the following commands from the repository root:
`C:\Users\tarun\Downloads\grand-pilgrimage-app-source`

```powershell
python -m pip install -r requirements.txt
npm install
```

### Run the frontend

From the repository root, start Vite:

```powershell
npm run dev
```

The React frontend runs at [http://localhost:5173](http://localhost:5173).
Vite proxies local API requests to Flask on port 5000. The frontend package
uses Axios for these local API calls.

### Run the backend

From the repository root (the directory containing `app.py`), start Flask:

```powershell
python app.py
```

The Flask API runs at [http://127.0.0.1:5000](http://127.0.0.1:5000).

Alternatively, run the backend and frontend together from the repository root:

```powershell
npm run dev
```

This `npm` script runs `python app.py` and Vite concurrently.

## Vercel frontend deployment

This repository is React/Vite + Flask. It is not a Next.js application.
For a Vercel frontend deployment:

- Set the Vercel Framework Preset to **Vite** (or allow `vercel.json` to select it).
- Set Root Directory to the repository root.
- Set Build Command to `npm run build`.
- Set Output Directory to `dist`.
- The committed `vercel.json` proxies `/api/*` to the Railway API using the Vercel project environment variable `BACKEND_URL` (the backend’s HTTPS origin without a trailing slash). Leave `VITE_API_URL` unset for the same-origin browser flow.

The Flask/Gunicorn backend runs on Railway using the included Dockerfile. Configure `CORS_ORIGINS` to include the exact Vercel frontend origin. The frontend uses `/api/auth/*` for account endpoints, keeping React routes and cookie-based authentication on the same browser origin. The original Flask account endpoints remain compatible for local clients.
The frontend can also be built with no `VITE_API_URL` for same-origin/local
deployments where an API proxy or backend is hosted at `/`.

Copy `.env.example` to `.env` and configure MySQL and SMTP before testing
registration, login, offers, or trip-curator requests. For a new database, run
`database/schema.sql`. For an existing database, first check whether the
one-time `database/migrations/001_admin_curator.sql` migration is already
applied; then apply `database/migrations/002_saved_journeys.sql` and
`database/migrations/003_trip_expenses.sql` followed by
`database/migrations/004_otp_rate_limits.sql`, in order. Never commit `.env`
or paste credentials into chat.

Set `INITIAL_ADMIN_EMAIL` and a unique `INITIAL_ADMIN_PASSWORD` of at least 16
characters, then run `python app.py --bootstrap-admin` once. Remove both
bootstrap variables afterward. Admins sign in through the regular OTP login;
there is no public admin registration.

Set `CORS_ORIGINS` to the exact deployed frontend origin and set `AUTH_SECRET`
to a random value of at least 32 characters in production. The supplied Dockerfile runs a single Gunicorn worker with four threads (the in-process geocoder rate limit is shared by those threads). Full production startup fails if the database, SMTP, CORS, or session-secret settings are missing.

For a deliberately limited public portfolio demo, set `SACREDMILES_PUBLIC_DEMO=true`, `FLASK_ENV=production`, a random `AUTH_SECRET` of at least 32 characters, `CORS_ORIGINS` to the exact HTTPS frontend origin, and `PORT=8080`. The API exposes public catalogue, trip types, geocoding and guest itinerary preview only; account, OTP, saved journeys, offers and other authenticated or database features return an explicit unavailable response. This is not a fake sign-in or a substitute for completing the full deployment. Remove the demo setting only after real MySQL schema and SMTP configurations are validated.
Railway's standard `MYSQLHOST`, `MYSQLPORT`, `MYSQLDATABASE`, `MYSQLUSER`, and
`MYSQLPASSWORD` variables are accepted; ensure the database service is attached
to the web service.
When deployed behind a reverse proxy, set `TRUSTED_PROXY_COUNT` to the exact
number of trusted proxies and ensure the edge proxy overwrites
`X-Forwarded-For`; leave it at `0` for direct connections.

The public Nominatim endpoint needs no API key. Keep its requests user-triggered,
respect the one-request-per-second application-wide limit, and use only public
place names. The server caches recent searches in memory; for multiple workers
or instances, route geocoding through a shared rate limiter/cache or configure a
compatible provider endpoint.

Temple story generation requires server-side `RADOX_API_KEY`; `RADOX_MODEL`
defaults to `gemini-3.7-flash`. Never put this key in frontend code or expose it
with a `VITE_`/`NEXT_PUBLIC_` prefix. The model generates storytelling from the
small destination description in `app.py`; it does not provide complete,
source-verified temple facts.

OTP verification requires `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`,
`SMTP_PASSWORD`, and `SMTP_FROM`. These are blank in `.env.example`, so email
verification is not configured until valid provider values are supplied.
Set `SMTP_USE_SSL=true` only for SMTP servers that require direct SSL.

Registration creates an inactive MySQL account and sends a five-minute OTP;
verification activates it. Codes use a cryptographic generator, are HMACed
with the Flask secret key (set a stable `AUTH_SECRET` in production) in MySQL,
and allow at most five guesses. Requests are
throttled per email (three per 15 minutes, at least 60 seconds apart) and per
client IP (ten per 15 minutes). A pending verification can be recovered after
refresh and resent from the same signed session; the pending cookie stores an
opaque challenge rather than the email address. Authenticated Flask sessions
contain only the account ID; the browser mirror stores only account ID and
role. Migration `004_otp_rate_limits.sql` is required for existing databases.
Applying it invalidates OTPs issued before the rollout; affected users should
request a fresh code.

## Commands

```powershell
npm run dev
npm run build
npm run preview
npm run server
python -m flask --app app run
```

Run the backend regression tests with `python -m unittest discover -s tests`.
Run `npm run build` to validate the frontend.
For an existing database, apply `database/migrations/002_saved_journeys.sql`
then `database/migrations/003_trip_expenses.sql`, and then
`database/migrations/004_otp_rate_limits.sql`. Fresh databases can use
`database/schema.sql`.

`python/itinerary_helper.py` is a standalone diagnostic tool that reads the
literal destination catalogue in `app.py`. It is not the live itinerary engine
and is not used by the web application:

```powershell
python python/itinerary_helper.py --days 7 --state "All India"
```

## Routes

| Route | Purpose |
|---|---|
| `/` | Journey-type selection |
| `/tours` | Searchable destination catalogue |
| `/destinations/:id` | Destination detail, evidence status, and planner handoff |
| `/map` | Public Leaflet map with destination markers |
| `/planner` | Origin search, must-visit selection, guest preview, and authenticated draft generation |
| `/login` | OTP-verified MySQL account login |
| `/register` | OTP-verified account registration |
| `/trips` | Saved itineraries and destination bucket list |
| `/trips/:tripId` | Saved trip route estimate, matched manual offers, and actual expenses |
| `/offers` | Current admin-published travel price offers |
| `/admin` | Admin offer and trip-curator dashboard |

## Data and itinerary behavior

The Flask API owns the destination catalogue and versioned plan contract in
`app.py`. A plan records its selected origin, requested and assigned duration,
required stops, destination days, route legs, estimate status, warnings, and
validation status. Required stops are retained; remaining suggestions are
selected by a deterministic nearest-next heuristic using straight-line
distances. There are no fabricated times or generic filler days.

Google Routes estimates use the selected origin and ordered stops and are
attached to the same plan shown in the timeline and map. If the provider is
unconfigured or fails, the plan remains available and the road estimate status
is explicit. Even a successful aggregate road estimate is not a timetable,
feasibility guarantee, or booking.

Destination records now include provisional site taxonomy and a structured
editorial content/source status. The reusable detail page does not present
legacy descriptions as verified: source lists, historical context, visitor
guidance, nearby attractions, and image credits remain pending review. Track
the 35 records in
[the destination source register](docs/SACREDMILES-DESTINATION-SOURCES.md);
do not treat provisional classifications as a completed fact check.

The original planning artifacts in the parent workspace include a detailed
pilgrimage document, cost spreadsheet, prompt, and mind map. They are source
requirements and reference material; they are not imported at runtime.

## Security and privacy

- Do not add real API keys, passwords, tokens, or database credentials.
- Do not commit `.env` or `.env.local`.
- Do not include production user data in sample files or project ZIPs.
- Keep future provider credentials server-side.

## Contribution guide

See [CONTRIBUTING.md](./CONTRIBUTING.md) for local validation and review
guidance.
