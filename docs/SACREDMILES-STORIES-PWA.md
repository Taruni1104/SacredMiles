# Stories and installable SacredMiles app

The React/JavaScript frontend now presents a complete written narrative for each of the 35 destinations, with editorial context and source links. All existing destination research sections, trip-planner links, saved-place controls, account features and Flask contracts are preserved. The written story collection is available without sign-in.

The reviewed media manifest contains 22 completed films (21 destination films plus a clearly labelled Braj regional film), 35 narration podcasts and separate attribution records, with 93 public media/metadata archive downloads verified by byte-range responses. Three films and Tirumala’s podcast use same-origin static media; the remaining sources use the public release archive. If archive-hosted media is not playable in a particular browser, use the permanent download links. Thirteen destinations have complete written and audio-only stories, with no Watch control. Mathura has a separate shrine-specific podcast and a supplemental Braj regional film that explicitly does not depict Shri Krishna Janmasthan or its sanctum. The film player is intentionally lazy, and only loads media after the user chooses to watch or listen. Credits, license links and contextual footage notes are visible beside each available film; complete attribution records are downloadable, and the first three static credits are in `public/stories/CREDITS.txt`; the film files are not historical reenactments or contributor endorsements.

## Install and offline support

On Android, open in Chrome and use Install app / Add to Home screen. On iPhone or iPad, open in Safari, choose Share → Add to Home Screen. Desktop installation is browser-dependent. This is a web app (PWA), not a native App Store or Play Store submission.

After the initial online load and service-worker installation, the public application shell, destination catalogue, research and written stories are available offline. Auth/session/API requests, payment or booking services, private content, external map resources, and audio/video bytes are not placed in the service-worker cache. Live planning, account access, films and updates require a connection. New versions replace the old public-shell cache after the browser activates the updated worker.

## Verify

- `npm run build` creates the production frontend and versioned service-worker precache list.
- `node tests/test-stories.mjs` checks every destination's rendered story and legacy guide, media-state labels, public install manifest and offline-policy handlers.
- `python -m pytest -q` checks Flask routes, authorization boundaries, existing trip-planner behavior and the story/media catalogue. Build first to validate the production public assets and HTTP byte ranges.
- Real-device install behavior, browser visual QA and production deployment require verification against the intended HTTPS preview.

When adding a film, only register a completed, rights-reviewed, range-capable publicly accessible asset in `src/research/story-media.json`. Keep its actual duration, title and attribution accurate, and leave films without verified assets marked as not rendered. Do not use private links or put videos in the precache.
