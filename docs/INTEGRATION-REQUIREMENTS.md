# Integration Requirements

This document records integration contracts and remaining gaps in the current
React/Vite + Flask prototype. It is not a claim that every listed provider or
database path has been live-tested.

## Maps and routing

Purpose:

- Render destination markers.
- Calculate route order.
- Estimate travel distance and duration.
- Draw the selected itinerary route.

Required contract:

- Geocode or accept trusted latitude/longitude.
- Return route legs with distance, duration, and mode.
- Enforce request timeouts and provider error handling.
- Never expose private provider keys in client-side code.

The current map uses Leaflet with OpenStreetMap tiles and does not require an
API key.

The planner now exposes a server-only `/api/travel-data` boundary. When
`GOOGLE_MAPS_SERVER_KEY` is configured, it requests Google Routes distance,
duration, and encoded polyline data plus Google Places opening hours. Provider
responses include a retrieval timestamp and are never replaced with local
estimates when unavailable. Live provider responses may not have been verified
in this environment.

## Persistence

The current MySQL backend has code paths for user accounts, HMAC-protected OTP
records and rate-limit buckets, admin-published travel offers, curator
requests, account-owned saved itineraries and bucket-list entries, and trip
expenses. Saved journeys, expenses, and OTP rate limits require migrations 002,
003, and 004 respectively on existing databases. Live MySQL persistence and
SMTP delivery have not been certified in this environment.

Future entities:

- A canonical, reviewed destination data source.
- Verified transport routes and schedules.
- Accommodation and events.
- User preferences and reviews.
- Sourced monetary cost estimates.

The schema includes `travel_costs` and `transport_schedules`, but runtime
user-facing cost/schedule flows do not currently query them. Records must
include a source URL and recent verification timestamp before a future integration
uses them.

## AI temple stories

The optional `/api/temple-story` endpoint uses a server-only Radox API key to
generate a cultural story from a known temple's name, state, and description.
It requires a signed-in session and returns a disclaimer. This is storytelling,
not a source-verified temple guide.

Any future expansion of AI-generated travel content should:

- Receive validated, structured preferences.
- Preserve mandatory destinations.
- Return schema-validated JSON rather than unstructured text.
- Apply deterministic route and safety checks after model output.
- Avoid sending secrets or unnecessary personal data.
- Record provider errors without silently returning a successful-looking plan.

AI should assist with explanations and suggestions; it should not be the sole
source of truth for distances, schedules, prices, or temple opening rules.

## Authentication and booking

Authentication currently protects itinerary generation, temple stories, and
curator requests. The admin role is bootstrapped out of band and protects offer
management and all-user curator requests. Manual curator requests are not
confirmed bookings and do not collect payments.

Registration and login use cryptographically generated six-character codes,
five-minute expiry, up to five verification attempts, and HMAC-protected code
hashes. Issuance is throttled per email and client IP; resending requires the
same pending signed session, which stores an opaque challenge rather than the
email and allows the page to recover after a refresh. Authenticated Flask
sessions contain only the account ID;
the browser's local mirror contains only the ID and role used by the UI.
Existing databases must apply `database/migrations/004_otp_rate_limits.sql`.
Behind a reverse proxy, configure `TRUSTED_PROXY_COUNT` only when the proxy
overwrites `X-Forwarded-For`.

Production booking integrations should protect:

- Saved itineraries.
- Travel history.
- Personal preferences.
- Reviews.
- Booking records.

Payment and booking integrations require server-side credential storage,
provider webhooks, idempotency, audit logging, and explicit consent flows.

## Redis

Redis is not used. Local development must not require it.

## Configuration policy

Use `.env.example` for names only. Never commit real values in `.env`, logs,
screenshots, ZIP files, or documentation.
