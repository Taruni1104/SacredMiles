# SacredMiles restoration audit

Source comparison: original Oct 30 commit `f3df93b` (Next.js / optional Express) vs Dec 22 `b3c1348` (Vite/Flask rewrite) vs deployed media and database-backed branch `b447a70`.

The Dec 22 architecture conversion removed the standalone budget, booking, expenses, bucket list and review URLs and the complete original destination-research asset collection. This restore ports their useful behavior into React/JavaScript and preserves the current Python/Flask server, MySQL account persistence, OTP email handling and destination audio/video player. This is not a reversion to Next.js/Express.

| Feature | Restored implementation |
| --- | --- |
| Editorial home | Original SacredMiles hero text and color direction |
| 35 detailed destination stories | Original draft JSON; fact claims explicitly unreviewed, legend separate, source references and historically checked official resources |
| Route transport | External Uber/Rapido/IRCTC/bus searches per leg; no booking or payment |
| Budget | Original estimate categories, traveler count and contingency rate, adapted to current plan; estimates are clearly assumptions |
| Booking checklist | Manual status per current journey, tab-scoped; not provider status |
| Expenses | Original URL and CSV export; existing authenticated trip expenses database |
| Bucket list | Original URL mapped to existing authenticated account places and saved journeys |
| Price reports | User's own submitted actual price records in MySQL; admin review/reject, never treated as verified prices |
| Content review | Admin-only UI for original research catalogue, price-report review; research file editing is not exposed |
| Original audio/video | Current media player preserved; synthetic narration and illustration limitations unchanged |

Live fare/availability, booking, payments, current official opening/visit rules, documentary-quality footage and AI-generated factual history remain outside verified functionality. No credentials needed for the guest catalogue or budget. Real OTP and account routes remain untouched.

## Deployment

Apply `database/migrations/005_price_reports.sql` once to the existing MySQL schema with the database administrator, preserving all existing records. It only creates the new table if missing. Do not reset the database or grant root to the runtime app. An entirely new database may run the existing bootstrap process, which verifies the updated 13-table manifest. Existing users, trips, expense rows, OTP and session settings are unaffected.

Deploy the React frontend and compatible Flask revision together after testing. Keep `BACKEND_URL`, OTP relay credentials, API keys and auth secrets unchanged. Review authenticated registration, itinerary editing, full saved-journey access, saved places, expenses and report ownership / admin review in an isolated test account before promotion.
