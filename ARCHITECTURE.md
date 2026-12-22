# SacredMiles Architecture

## Scope

SacredMiles is a React/Vite and Flask prototype for exploring Indian pilgrimage
destinations, viewing them on a map, and generating a simple day-by-day
itinerary.

The frontend stack is semantic HTML rendered through React JSX, Bootstrap 5,
and custom CSS. Vite provides development and build tooling. Flask provides
the JSON API and serves the production React build.

The current application is a prototype with a small MySQL-backed account and
operations layer:

- Destination data is returned by the Flask API.
- Itinerary generation is deterministic and handled by Flask.
- MySQL stores accounts, OTP verifications, admin offers, trip-curator
  requests, saved journeys, bucket-list ownership, and hashed OTP rate-limit
  buckets.
- Existing browser-local saves remain available for explicit import; server
  records are the account-backed source of truth after migration.
- Authentication and AI temple storytelling are implemented; live booking and
  payment services are not.
- OTP issuance is HMAC-rate-limited per email and client IP; refresh recovery
  uses a pending verification session, and authenticated cookie sessions keep
  only the account ID.
- Leaflet is loaded only in the browser because it depends on browser APIs.

## Runtime flow

```text
Home (/)
  -> user selects a trip type
  -> /planner?type=<trip-type>

Tours (/tours)
  -> reads the Flask DESTINATIONS catalogue
  -> filters by name, state, site type, or tradition
  -> links each result to /destinations/:id

Destination detail (/destinations/:id)
  -> displays the reusable content structure and explicit review status
  -> links the selected destination into the planner as a must-visit
  -> does not imply that legacy copy or provisional taxonomy is verified

Map (/map)
  -> renders public destination coordinates as Leaflet markers
  -> opens the selected plan when navigated from the planner
  -> otherwise optionally shows the latest saved plan

Planner (/planner)
  -> searches for a public starting place through a user-triggered Nominatim request
  -> collects duration, region, trip preference, and optional required stops
  -> offers a capped three-day guest preview
  -> requires a signed-in user for longer drafts, Google Routes estimates, and saving
  -> renders the same plan contract used by the map

My journeys (/trips)
  -> loads account-owned journeys and bucket-list records from MySQL
  -> imports compatible browser-local saves only after explicit user action
  -> opens, duplicates, updates, or deletes saved journeys with owner checks

Saved trip details (/trips/:tripId)
  -> shows route distance/time separately from financial estimates
  -> lists only exact-route manual offers with source and validity
  -> records actual expenses per saved trip and groups totals by currency

Trip curator
  -> stores a user's plan contract as a manual follow-up request

Admin (/admin)
  -> publishes sourced, time-limited manual prices
  -> reviews curator requests and contacts the user by email
```

## Source layout

- `src/App.jsx`: React Router application and shared API loading.
- `src/pages/`: route-level React JSX pages.
- `src/components/`: navigation, map, and timeline JSX components.
- `src/storage.jsx`: minimal browser session mirror/cache, explicit local-save
  import, and authenticated saved-trip/bucket-list API calls.
- `app.py`: Flask API, authentication, MySQL offers/requests, and itinerary
  generation.
- `db.py`: environment-configured MySQL connections.
- `src/styles.css`: shared application styles.
- `database/schema.sql`: MySQL schema for users, OTPs/rate limits, offers,
  curator requests, and saved-journey data.
- `python/itinerary_helper.py`: standalone diagnostic tool that parses the
  literal `DESTINATIONS` assignment in `app.py`; it is not the live planner.

## Data model currently implemented

Each destination in the catalogue has:

```js
{
  id,
  name,
  state,
  siteType,
  tradition,
  planningCategory,
  taxonomyStatus,
  storyEligible,
  time_needed,
  lat,
  lng,
  description,
  content: {
    descriptionStatus,
    historicalBackground,
    religiousSignificance,
    legendsAndTraditions,
    visitorInformation,
    travelInformation,
    nearbyAttractions,
    images,
    sources,
    verification
  }
}
```

The 35 IDs remain stable. Taxonomy is provisional and all descriptions are
unverified. `sources` is currently empty for every record; historical and
visitor content, image rights/attribution, and coordinate validation remain
editorial work. The authoritative work queue is
`docs/SACREDMILES-DESTINATION-SOURCES.md`. The `time_needed` field is stored
but is not yet used by itinerary generation.

## Plan contract v1

`POST /api/itinerary-preview` and authenticated `POST /api/itinerary` return
the same plan shape (the preview response wraps it in `{ previewOnly, plan }`).
The plan records:

- `schemaVersion`, `planId`, and `createdAt`.
- `origin` and its source/retrieval time.
- `scope` (region, preference, and required destination IDs).
- `duration` (requested, planned, and unassigned days).
- `travelDates`, explicitly marked `not_selected` until dates affect planning.
- Ordered `stops`, `days`, and geographic `legs`.
- `routeEstimate` with status, provider, freshness, aggregate distance/duration,
  optional road geometry, and per-leg estimates.
- `feasibility` and user-facing `warnings`.

Invalid origins, region/preference values, required stop IDs, cross-region stops,
duplicate stops, and required stops exceeding the trip duration return actionable
4xx errors.

## Current itinerary draft algorithm

1. The user searches for a public Indian town, station, airport, or landmark and
   explicitly selects one of up to five results.
2. The API filters the catalogue by the selected region and validates all
   required destination IDs.
3. Required destinations are sequenced first using straight-line distance;
   remaining destinations are selected with a nearest-next heuristic that
   considers the chosen pilgrimage/sightseeing preference.
4. At most one catalogue destination is assigned per requested day. Days left
   without a destination remain unassigned and are reported; generic filler
   days are not created.
5. Geographic legs contain great-circle estimates, not road distances. The
   authenticated planner may separately request Google Routes data; returned
   aggregate and per-leg estimates and road geometry are attached to the same
   plan object.

The result is still an illustrative draft, not an optimized or feasibility-
checked itinerary. It does not plan dates, opening hours, visit duration,
transport schedules, overnight travel, costs, or return travel. Google Routes
is optional and, even when available, supplies driving estimates rather than a
day-by-day schedule.

## Nominatim usage and privacy

Origin lookup is a proxy request triggered only when the user submits the search
form; there is no autocomplete. Requests are restricted to India, include a
SacredMiles User-Agent, and are limited to at most one provider request per
second per Flask process. Recent results are cached in memory by a hash of the
query. The UI instructs users to submit public place names, not private
addresses, and displays OpenStreetMap attribution. A multi-worker or
multi-instance deployment must use a shared rate-limited proxy/cache or a
compatible self-hosted/provider endpoint; the in-process limiter alone is not
global. Follow the [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/).

## Production gaps

Before production, the application still needs:

1. Apply and verify the saved-journey migration against a configured test
   database; the local environment had no MySQL configuration.
2. Verify migration `003_trip_expenses.sql` and expense ownership/CRUD against
   a configured database; no verified financial estimate rates are available.
3. Apply and verify migration `004_otp_rate_limits.sql`; all application
   instances must share the same MySQL database, and proxy forwarding must be
   configured to match the trusted deployment topology.
4. Add distributed rate limiting for login and paid AI requests.
5. Backups, monitoring, audit logging, and operational alerts.
6. A feasibility-aware itinerary engine that uses road travel times, dates,
   visit-duration data, and an explicit return-journey choice.
7. Verified sources for temple facts, prices, route schedules, and availability.

The current manual price offers are not real-time availability. Redis or
another shared rate-limit/session service may be needed when scaling across
multiple app instances.
