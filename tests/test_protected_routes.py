import copy
import os
import unittest
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import app as yatra
from cmail import EmailDeliveryError, send_mail


class MockProviderResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return {"choices": [{"message": {"content": "A test story."}}]}


class MockNominatimResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return [
            {
                "display_name": "Chennai Central, Chennai, Tamil Nadu, India",
                "lat": "13.0827",
                "lon": "80.2707",
            }
        ]


class MockRoutesResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return {
            "routes": [
                {
                    "distanceMeters": 121000,
                    "duration": "8100s",
                    "polyline": {"encodedPolyline": "mock-road-geometry"},
                    "legs": [{"distanceMeters": 121000, "duration": "8100s"}],
                }
            ]
        }


class MemoryConnection:
    def commit(self):
        pass

    def rollback(self):
        pass


class MemoryCursor:
    def __init__(self, store):
        self.store = store
        self.rows = []
        self.rowcount = 0

    def execute(self, query, params=()):
        statement = " ".join(query.lower().split())
        self.rows = []
        self.rowcount = 0
        if statement.startswith("insert into saved_trips"):
            trip_id, user_id, client_key, name, plan_data = params
            existing = next(
                (row for row in self.store["trips"].values()
                 if row["user_id"] == user_id and row["client_key"] == client_key),
                None,
            )
            if not existing:
                now = datetime.now(timezone.utc)
                self.store["trips"][trip_id] = {
                    "id": trip_id,
                    "user_id": user_id,
                    "client_key": client_key,
                    "name": name,
                    "plan_data": plan_data,
                    "created_at": now,
                    "updated_at": now,
                }
                self.rowcount = 1
        elif statement.startswith("select id, name, plan_data, created_at, updated_at from saved_trips"):
            if "client_key = %s" in statement:
                user_id, client_key = params
                self.rows = [
                    row for row in self.store["trips"].values()
                    if row["user_id"] == user_id and row["client_key"] == client_key
                ]
            elif "where id = %s and user_id = %s" in statement:
                trip_id, user_id = params
                row = self.store["trips"].get(trip_id)
                self.rows = [row] if row and row["user_id"] == user_id else []
            else:
                user_id = params[0]
                self.rows = sorted(
                    [row for row in self.store["trips"].values() if row["user_id"] == user_id],
                    key=lambda row: row["updated_at"],
                    reverse=True,
                )
        elif statement.startswith("update saved_trips"):
            name, plan_data, trip_id, user_id = params
            row = self.store["trips"].get(trip_id)
            if row and row["user_id"] == user_id:
                row["name"] = name
                row["plan_data"] = plan_data
                row["updated_at"] = datetime.now(timezone.utc)
                self.rowcount = 1
        elif statement.startswith("delete from saved_trips"):
            trip_id, user_id = params
            row = self.store["trips"].get(trip_id)
            if row and row["user_id"] == user_id:
                del self.store["trips"][trip_id]
                self.store["expenses"] = [
                    expense for expense in self.store["expenses"]
                    if expense["trip_id"] != trip_id or expense["user_id"] != user_id
                ]
                self.rowcount = 1
        elif statement.startswith("select id from saved_trips where id = %s and user_id = %s"):
            trip_id, user_id = params
            row = self.store["trips"].get(trip_id)
            self.rows = [{"id": trip_id}] if row and row["user_id"] == user_id else []
        elif statement.startswith("select e.id, e.trip_id, e.category"):
            trip_id, user_id = params
            self.rows = [
                expense for expense in self.store["expenses"]
                if expense["trip_id"] == trip_id and expense["user_id"] == user_id
            ]
        elif statement.startswith("select id, trip_id, category, amount, currency, spent_on, note, created_at, updated_at from trip_expenses"):
            expense_id, trip_id, user_id = params
            self.rows = [
                expense for expense in self.store["expenses"]
                if expense["id"] == expense_id
                and expense["trip_id"] == trip_id
                and expense["user_id"] == user_id
            ]
        elif statement.startswith("insert into trip_expenses"):
            expense_id, trip_id, user_id, category, amount, currency, spent_on, note = params
            now = datetime.now(timezone.utc)
            self.store["expenses"].append({
                "id": expense_id,
                "trip_id": trip_id,
                "user_id": user_id,
                "category": category,
                "amount": amount,
                "currency": currency,
                "spent_on": spent_on,
                "note": note,
                "created_at": now,
                "updated_at": now,
            })
            self.rowcount = 1
        elif statement.startswith("update trip_expenses"):
            category, amount, currency, spent_on, note, expense_id, trip_id, user_id = params
            expense = next(
                (item for item in self.store["expenses"]
                 if item["id"] == expense_id and item["trip_id"] == trip_id and item["user_id"] == user_id),
                None,
            )
            if expense:
                expense.update({
                    "category": category,
                    "amount": amount,
                    "currency": currency,
                    "spent_on": spent_on,
                    "note": note,
                    "updated_at": datetime.now(timezone.utc),
                })
                self.rowcount = 1
        elif statement.startswith("delete from trip_expenses"):
            expense_id, trip_id, user_id = params
            existing = len(self.store["expenses"])
            self.store["expenses"] = [
                expense for expense in self.store["expenses"]
                if expense["id"] != expense_id or expense["trip_id"] != trip_id or expense["user_id"] != user_id
            ]
            self.rowcount = existing - len(self.store["expenses"])
        elif statement.startswith("delete from otp_rate_limits"):
            cutoff = params[0]
            self.store["otp_rate_limits"] = {
                key: row for key, row in self.store["otp_rate_limits"].items()
                if row["last_requested_at"] is None or row["last_requested_at"] >= cutoff
            }
        elif statement.startswith("insert ignore into otp_rate_limits"):
            bucket_key, now = params
            self.store["otp_rate_limits"].setdefault(bucket_key, {
                "window_started_at": now,
                "request_count": 0,
                "last_requested_at": None,
            })
        elif statement.startswith("select window_started_at, request_count, last_requested_at from otp_rate_limits"):
            bucket_key = params[0]
            row = self.store["otp_rate_limits"].get(bucket_key)
            self.rows = [row] if row else []
        elif statement.startswith("update otp_rate_limits"):
            window_started_at, request_count, last_requested_at, bucket_key = params
            row = self.store["otp_rate_limits"].get(bucket_key)
            if row:
                row.update({
                    "window_started_at": window_started_at,
                    "request_count": request_count,
                    "last_requested_at": last_requested_at,
                })
                self.rowcount = 1
        elif statement.startswith("select code_hash, expires_at, attempts from otp_verifications"):
            email, purpose, challenge_hash = params
            record = self.store["otp_verifications"].get((email, purpose))
            self.rows = [record] if record and record["challenge_hash"] == challenge_hash else []
        elif statement.startswith("select email from otp_verifications where challenge_hash = %s and purpose = %s"):
            challenge_hash, purpose = params
            self.rows = [
                {"email": email}
                for (email, stored_purpose), record in self.store["otp_verifications"].items()
                if stored_purpose == purpose and record["challenge_hash"] == challenge_hash
            ]
        elif statement.startswith("select id, name, email, role, account_status from users where email = %s for update"):
            email = params[0]
            self.rows = [
                user for user in self.store["users"].values()
                if user["email"] == email
            ]
        elif statement.startswith("update users set account_status = 'active' where id = %s"):
            user_id = params[0]
            user = self.store["users"].get(user_id)
            if user:
                user["account_status"] = "active"
                self.rowcount = 1
        elif statement.startswith("delete from otp_verifications"):
            if "where expires_at < %s" in statement:
                cutoff = params[0]
                expired = [
                    key for key, record in self.store["otp_verifications"].items()
                    if record["expires_at"] < cutoff
                ][:100]
                for key in expired:
                    del self.store["otp_verifications"][key]
                self.rowcount = len(expired)
            else:
                email, purpose = params
                self.rowcount = int(self.store["otp_verifications"].pop((email, purpose), None) is not None)
        elif statement.startswith("update otp_verifications set attempts = attempts + 1"):
            email, purpose = params
            record = self.store["otp_verifications"].get((email, purpose))
            if record:
                record["attempts"] += 1
                self.rowcount = 1
        elif statement.startswith("select destination_id, created_at from user_bucket_list"):
            user_id = params[0]
            self.rows = sorted(
                [row for row in self.store["bucket"] if row["user_id"] == user_id],
                key=lambda row: row["created_at"],
                reverse=True,
            )
        elif statement.startswith("insert into user_bucket_list"):
            user_id, destination_id = params
            if not any(
                row["user_id"] == user_id and row["destination_id"] == destination_id
                for row in self.store["bucket"]
            ):
                self.store["bucket"].append({
                    "user_id": user_id,
                    "destination_id": destination_id,
                    "created_at": datetime.now(timezone.utc),
                })
                self.rowcount = 1
        elif statement.startswith("delete from user_bucket_list"):
            user_id, destination_id = params
            existing = len(self.store["bucket"])
            self.store["bucket"] = [
                row for row in self.store["bucket"]
                if row["user_id"] != user_id or row["destination_id"] != destination_id
            ]
            self.rowcount = existing - len(self.store["bucket"])
        else:
            raise AssertionError(f"Unexpected SQL in test: {statement}")

    def fetchone(self):
        return copy.deepcopy(self.rows[0]) if self.rows else None

    def fetchall(self):
        return copy.deepcopy(self.rows)

    def close(self):
        pass


@contextmanager
def memory_db_cursor(store, dictionary=False):
    yield MemoryConnection(), MemoryCursor(store)


class ProtectedRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = yatra.app.test_client()
        with yatra._nominatim_lock:
            yatra._nominatim_cache.clear()
            yatra._nominatim_last_request = 0

    def test_otp_generator_returns_six_cryptographically_selected_alphanumeric_characters(self):
        for _ in range(100):
            self.assertRegex(yatra.genotp(), r"^[A-Z0-9]{6}$")

    def test_otp_rate_limiter_enforces_email_cooldown_window_and_ip_limit(self):
        base = datetime(2026, 12, 21, 12, 0, 0)
        email_store = {"otp_rate_limits": {}}
        with patch.object(
            yatra,
            "db_cursor",
            side_effect=lambda dictionary=False: memory_db_cursor(email_store, dictionary),
        ):
            for attempt in range(3):
                result = yatra.consume_otp_rate_limit(
                    "pilgrim@example.com",
                    "login",
                    remote_addr="192.0.2.10",
                    now=base + timedelta(seconds=attempt * 60),
                )
                self.assertIsNone(result)
            with self.assertRaises(yatra.OtpRateLimitExceeded) as email_limit:
                yatra.consume_otp_rate_limit(
                    "pilgrim@example.com",
                    "login",
                    remote_addr="192.0.2.10",
                    now=base + timedelta(seconds=180),
                )
            self.assertEqual(email_limit.exception.retry_after, 720)
            self.assertIsNone(yatra.consume_otp_rate_limit(
                "pilgrim@example.com",
                "login",
                remote_addr="192.0.2.10",
                now=base + timedelta(seconds=900),
            ))

        ip_store = {"otp_rate_limits": {}}
        with patch.object(
            yatra,
            "db_cursor",
            side_effect=lambda dictionary=False: memory_db_cursor(ip_store, dictionary),
        ):
            for attempt in range(10):
                self.assertIsNone(yatra.consume_otp_rate_limit(
                    f"pilgrim{attempt}@example.com",
                    "login",
                    remote_addr="192.0.2.11",
                    now=base + timedelta(seconds=attempt * 20),
                ))
            with self.assertRaises(yatra.OtpRateLimitExceeded) as ip_limit:
                yatra.consume_otp_rate_limit(
                    "another@example.com",
                    "login",
                    remote_addr="192.0.2.11",
                    now=base + timedelta(seconds=200),
                )
            self.assertEqual(ip_limit.exception.retry_after, 700)

    def test_pending_otp_can_be_recovered_and_resend_requires_its_session(self):
        self.assertEqual(self.client.get("/otp/pending").status_code, 401)
        self.assertEqual(self.client.post("/otp/resend").status_code, 401)
        challenge_token = "A" * 43
        with self.client.session_transaction() as pending_session:
            pending_session["pending_verification"] = {
                "challengeToken": challenge_token,
                "purpose": "login",
            }
        with self.client.session_transaction() as pending_session:
            self.assertNotIn("email", pending_session["pending_verification"])
            self.assertEqual(pending_session["pending_verification"]["challengeToken"], challenge_token)

        store = {
            "otp_verifications": {
                ("pilgrim@example.com", "login"): {
                    "challenge_hash": yatra.hash_otp_challenge(challenge_token),
                }
            }
        }
        with patch.object(
            yatra,
            "db_cursor",
            side_effect=lambda dictionary=False: memory_db_cursor(store, dictionary),
        ):
            pending = self.client.get("/otp/pending")
            self.assertEqual(pending.status_code, 200)
            self.assertEqual(pending.get_json()["useremail"], "pilgrim@example.com")
            self.assertEqual(pending.get_json()["purpose"], "login")
            with patch.object(yatra, "create_or_replace_otp") as issue_code:
                resent = self.client.post("/otp/resend")
        self.assertEqual(resent.status_code, 200)
        issue_code.assert_called_once_with("pilgrim@example.com", "login", challenge_token)
        with patch.object(
            yatra,
            "db_cursor",
            side_effect=lambda dictionary=False: memory_db_cursor(store, dictionary),
        ):
            with patch.object(
                yatra,
                "create_or_replace_otp",
                side_effect=yatra.OtpRateLimitExceeded(37),
            ):
                limited = self.client.post("/otp/resend")
        self.assertEqual(limited.status_code, 429)
        self.assertEqual(limited.headers["Retry-After"], "37")
        mismatch = self.client.post(
            "/otpverify",
            json={"email": "pilgrim@example.com", "purpose": "registration", "otp": "ABC123"},
        )
        self.assertEqual(mismatch.status_code, 403)

    def test_successful_otp_sets_only_minimal_authenticated_session_state(self):
        email = "pilgrim@example.com"
        code = "AB12CD"
        expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=5)
        store = {
            "otp_verifications": {
                (email, "login"): {
                    "code_hash": yatra.hash_otp_code(code),
                    "challenge_hash": yatra.hash_otp_challenge("B" * 43),
                    "expires_at": expires_at,
                    "attempts": 0,
                }
            },
            "users": {
                "user-1": {
                    "id": "user-1",
                    "name": "Pilgrim",
                    "email": email,
                    "role": "user",
                    "account_status": "active",
                }
            },
        }
        with self.client.session_transaction() as pending_session:
            pending_session["pending_verification"] = {
                "challengeToken": "B" * 43,
                "purpose": "login",
            }
        with patch.object(
            yatra,
            "db_cursor",
            side_effect=lambda dictionary=False: memory_db_cursor(store, dictionary),
        ):
            response = self.client.post(
                "/otpverify",
                json={"email": email, "purpose": "login", "otp": code},
            )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.client.get_cookie("session"))
        with self.client.session_transaction() as authenticated_session:
            self.assertEqual(authenticated_session["userid"], "user-1")
            self.assertNotIn("user_email", authenticated_session)
            self.assertNotIn("user_name", authenticated_session)
            self.assertNotIn("role", authenticated_session)
            self.assertNotIn("pending_verification", authenticated_session)

    def test_otp_expiry_attempt_cap_and_failed_attempt_count_are_enforced(self):
        email = "pilgrim@example.com"
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        cases = (
            (now - timedelta(seconds=1), 0, 401),
            (now + timedelta(minutes=5), yatra.OTP_MAX_ATTEMPTS, 429),
        )
        for expires_at, attempts, expected_status in cases:
            store = {
                "otp_verifications": {
                    (email, "login"): {
                        "code_hash": yatra.hash_otp_code("AB12CD"),
                        "challenge_hash": yatra.hash_otp_challenge("C" * 43),
                        "expires_at": expires_at,
                        "attempts": attempts,
                    }
                },
                "users": {},
            }
            with self.client.session_transaction() as pending_session:
                pending_session["pending_verification"] = {
                    "challengeToken": "C" * 43,
                    "purpose": "login",
                }
            with patch.object(
                yatra,
                "db_cursor",
                side_effect=lambda dictionary=False: memory_db_cursor(store, dictionary),
            ):
                response = self.client.post(
                    "/otpverify",
                    json={"email": email, "purpose": "login", "otp": "AB12CD"},
                )
            self.assertEqual(response.status_code, expected_status)

        store = {
            "otp_verifications": {
                (email, "login"): {
                    "code_hash": yatra.hash_otp_code("AB12CD"),
                    "challenge_hash": yatra.hash_otp_challenge("D" * 43),
                    "expires_at": now + timedelta(minutes=5),
                    "attempts": 0,
                }
            },
            "users": {},
        }
        with self.client.session_transaction() as pending_session:
            pending_session["pending_verification"] = {
                "challengeToken": "D" * 43,
                "purpose": "login",
            }
        with patch.object(
            yatra,
            "db_cursor",
            side_effect=lambda dictionary=False: memory_db_cursor(store, dictionary),
        ):
            response = self.client.post(
                "/otpverify",
                json={"email": email, "purpose": "login", "otp": "WRONG1"},
            )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(store["otp_verifications"][(email, "login")]["attempts"], 1)

    def test_guest_cannot_generate_or_submit_private_content(self):
        protected_requests = (
            ("/api/itinerary", {"days": 3}),
            ("/api/travel-data", {"destinations": []}),
            ("/api/temple-story", {"destinationId": "kashi"}),
            ("/api/curator-requests", {"trip": {}}),
            ("/api/saved-trips", {"name": "Trip", "plan": {}}),
            ("/api/saved-trips/test-trip/expenses", {"category": "meals"}),
            ("/api/bucket-list", {"destinationId": "kashi"}),
            ("/api/admin/offers", {"title": "Offer"}),
        )
        for endpoint, payload in protected_requests:
            with self.subTest(endpoint=endpoint):
                response = self.client.post(endpoint, json=payload)
                self.assertEqual(response.status_code, 401)
        self.assertEqual(self.client.get("/api/saved-trips").status_code, 401)
        self.assertEqual(self.client.get("/api/saved-trips/test-trip/expenses").status_code, 401)
        self.assertEqual(self.client.get("/api/bucket-list").status_code, 401)

    def test_guest_can_request_bounded_itinerary_preview(self):
        response = self.client.post(
            "/api/itinerary-preview",
            json={
                "days": 48,
                "state": "Uttarakhand",
                "tripType": "pilgrimage",
                "origin": {
                    "name": "Chennai Central, Chennai, Tamil Nadu, India",
                    "coordinates": [13.0827, 80.2707],
                },
            },
        )

        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertTrue(result["previewOnly"])
        plan = result["plan"]
        self.assertEqual(plan["schemaVersion"], 1)
        self.assertEqual(plan["duration"]["requestedDays"], 48)
        self.assertEqual(plan["duration"]["plannedDays"], 3)
        self.assertEqual(plan["origin"]["name"], "Chennai Central, Chennai, Tamil Nadu, India")
        self.assertEqual(len(plan["days"]), 3)
        self.assertEqual(plan["routeEstimate"]["status"], "not_requested")
        self.assertTrue(all(
            "time" not in activity
            for day in plan["days"]
            for activity in day["activities"]
        ))
        self.assertNotIn("Unscheduled buffer", " ".join(day["location"] for day in plan["days"]))

    def test_all_destinations_expose_provisional_content_and_correct_site_taxonomy(self):
        response = self.client.get("/api/destinations")

        self.assertEqual(response.status_code, 200)
        destinations = response.get_json()
        self.assertEqual(len(destinations), 35)
        self.assertEqual(len({destination["id"] for destination in destinations}), 35)
        self.assertTrue(all(
            destination["taxonomyStatus"] == "provisional"
            and destination["content"]["descriptionStatus"] == "unverified"
            and destination["content"]["verification"]["status"] == "needs_review"
            and destination["content"]["sources"] == []
            for destination in destinations
        ))
        self.assertTrue(all("type" not in destination for destination in destinations))
        golden_temple = next(item for item in destinations if item["id"] == "goldentemple")
        self.assertEqual(golden_temple["siteType"], "sikh_gurdwara")
        self.assertEqual(golden_temple["tradition"], "Sikh")
        self.assertFalse(golden_temple["storyEligible"])

    def test_account_saved_trips_and_bucket_list_are_owner_scoped(self):
        store = {"trips": {}, "bucket": [], "expenses": []}
        origin, origin_error = yatra.validate_origin({
            "name": "Chennai Central, India",
            "coordinates": [13.0827, 80.2707],
        })
        self.assertIsNone(origin_error)
        plan = yatra.generate_itinerary(3, "All India", "balanced", origin, [])
        payload = {"name": "Test journey", "plan": plan}

        with patch.object(
            yatra,
            "db_cursor",
            side_effect=lambda dictionary=False: memory_db_cursor(store, dictionary),
        ):
            with self.client.session_transaction() as user_session:
                user_session["userid"] = "user-one"
            created = self.client.post("/api/saved-trips", json=payload)
            self.assertEqual(created.status_code, 201)
            trip_id = created.get_json()["id"]

            expense_response = self.client.post(
                f"/api/saved-trips/{trip_id}/expenses",
                json={
                    "category": "meals",
                    "amount": "12.50",
                    "currency": "inr",
                    "spentOn": "2026-12-20",
                    "note": "Lunch",
                },
            )
            self.assertEqual(expense_response.status_code, 201)
            expense = expense_response.get_json()
            self.assertEqual(expense["amount"], "12.50")
            self.assertEqual(expense["currency"], "INR")
            self.assertEqual(len(self.client.get(f"/api/saved-trips/{trip_id}/expenses").get_json()), 1)
            invalid_expense = self.client.post(
                f"/api/saved-trips/{trip_id}/expenses",
                json={"category": [], "amount": "1.001", "currency": "INR", "spentOn": "bad"},
            )
            self.assertEqual(invalid_expense.status_code, 400)
            updated_expense = self.client.put(
                f"/api/saved-trips/{trip_id}/expenses/{expense['id']}",
                json={
                    "category": "transport",
                    "amount": "14.10",
                    "currency": "USD",
                    "spentOn": "2026-12-21",
                    "note": "",
                },
            )
            self.assertEqual(updated_expense.status_code, 200)
            self.assertEqual(updated_expense.get_json()["currency"], "USD")

            repeated = self.client.post("/api/saved-trips", json=payload)
            self.assertEqual(repeated.status_code, 201)
            self.assertEqual(repeated.get_json()["id"], trip_id)
            self.assertEqual(len(self.client.get("/api/saved-trips").get_json()), 1)

            updated = self.client.put(
                f"/api/saved-trips/{trip_id}",
                json={"name": "Renamed journey", "plan": plan},
            )
            self.assertEqual(updated.status_code, 200)
            self.assertEqual(updated.get_json()["name"], "Renamed journey")

            duplicate = self.client.post(f"/api/saved-trips/{trip_id}/duplicate", json={})
            self.assertEqual(duplicate.status_code, 201)
            self.assertNotEqual(duplicate.get_json()["id"], trip_id)
            self.assertNotEqual(duplicate.get_json()["plan"]["planId"], plan["planId"])
            self.assertEqual(duplicate.get_json()["plan"]["routeEstimate"]["status"], "not_requested")

            with self.client.session_transaction() as user_session:
                user_session["userid"] = "user-two"
            self.assertEqual(self.client.get("/api/saved-trips").get_json(), [])
            self.assertEqual(self.client.get(f"/api/saved-trips/{trip_id}").status_code, 404)
            self.assertEqual(self.client.delete(f"/api/saved-trips/{trip_id}").status_code, 404)
            self.assertEqual(self.client.get(f"/api/saved-trips/{trip_id}/expenses").status_code, 404)
            self.assertEqual(
                self.client.post(
                    f"/api/saved-trips/{trip_id}/expenses",
                    json={
                        "category": "meals",
                        "amount": "5.00",
                        "currency": "INR",
                        "spentOn": "2026-12-21",
                    },
                ).status_code,
                404,
            )
            self.assertEqual(
                self.client.put(
                    f"/api/saved-trips/{trip_id}/expenses/{expense['id']}",
                    json={
                        "category": "meals",
                        "amount": "5.00",
                        "currency": "INR",
                        "spentOn": "2026-12-21",
                    },
                ).status_code,
                404,
            )
            self.assertEqual(
                self.client.delete(f"/api/saved-trips/{trip_id}/expenses/{expense['id']}").status_code,
                404,
            )
            self.assertEqual(
                self.client.post("/api/bucket-list", json={"destinationId": "kashi"}).status_code,
                201,
            )
            self.assertEqual(self.client.get("/api/bucket-list").get_json()[0]["destinationId"], "kashi")

            with self.client.session_transaction() as user_session:
                user_session["userid"] = "user-one"
            self.assertEqual(self.client.get("/api/bucket-list").get_json(), [])
            self.assertEqual(self.client.delete("/api/bucket-list/kashi").get_json()["removed"], False)
            self.assertEqual(
                self.client.delete(f"/api/saved-trips/{trip_id}/expenses/{expense['id']}").status_code,
                200,
            )
            self.assertEqual(self.client.delete(f"/api/saved-trips/{trip_id}").status_code, 200)
            self.assertEqual(len(self.client.get("/api/saved-trips").get_json()), 1)

    def test_origin_search_is_user_triggered_cached_and_attributed(self):
        with patch.object(yatra, "NOMINATIM_USER_AGENT", "SacredMiles-Test/1.0"):
            with patch.object(
                yatra.requests,
                "get",
                return_value=MockNominatimResponse(),
            ) as provider:
                first = self.client.post(
                    "/api/geocode-origin",
                    json={"query": " Chennai Central "},
                )
                second = self.client.post(
                    "/api/geocode-origin",
                    json={"query": "chennai central"},
                )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(len(first.get_json()["results"]), 1)
        self.assertEqual(first.get_json()["results"][0]["coordinates"], [13.0827, 80.2707])
        self.assertEqual(first.get_json()["attribution"], "© OpenStreetMap contributors")
        self.assertEqual(provider.call_count, 1)
        self.assertEqual(provider.call_args.kwargs["headers"]["User-Agent"], "SacredMiles-Test/1.0")
        self.assertEqual(provider.call_args.kwargs["params"]["countrycodes"], "in")
        self.assertEqual(provider.call_args.kwargs["params"]["limit"], 5)

    def test_origin_search_rejects_invalid_input_without_provider_call(self):
        with patch.object(yatra.requests, "get") as provider:
            response = self.client.post(
                "/api/geocode-origin",
                json={"query": "x"},
            )

        self.assertEqual(response.status_code, 400)
        provider.assert_not_called()

    def test_origin_provider_requests_are_throttled(self):
        monotonic_values = [10.0, 10.05, 10.5, 10.55]
        with patch.object(yatra.time, "monotonic", side_effect=monotonic_values):
            with patch.object(yatra.time, "sleep") as sleep:
                with patch.object(
                    yatra.requests,
                    "get",
                    side_effect=[MockNominatimResponse(), MockNominatimResponse()],
                ):
                    first = self.client.post(
                        "/api/geocode-origin",
                        json={"query": "Chennai Central"},
                    )
                    second = self.client.post(
                        "/api/geocode-origin",
                        json={"query": "Madurai"},
                    )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        sleep.assert_called_once()
        self.assertAlmostEqual(sleep.call_args.args[0], 0.55)

    def test_plan_preserves_required_destinations_and_reports_unassigned_days(self):
        with self.client.session_transaction() as user_session:
            user_session["userid"] = "test-user"

        response = self.client.post(
            "/api/itinerary",
            json={
                "days": 4,
                "state": "Uttarakhand",
                "tripType": "balanced",
                "requiredDestinationIds": ["kedarnath"],
                "origin": {
                    "name": "Dehradun, Uttarakhand, India",
                    "coordinates": [30.3165, 78.0322],
                },
            },
        )

        self.assertEqual(response.status_code, 200)
        plan = response.get_json()
        self.assertEqual(plan["scope"]["requiredDestinationIds"], ["kedarnath"])
        self.assertIn("kedarnath", [stop["destinationId"] for stop in plan["stops"]])
        self.assertEqual(plan["duration"]["requestedDays"], 4)
        self.assertEqual(plan["duration"]["plannedDays"], 3)
        self.assertEqual(plan["duration"]["unassignedDays"], 1)
        self.assertEqual(len(plan["days"]), 3)
        self.assertIn("no filler days", " ".join(plan["warnings"]).lower())

    def test_plan_rejects_required_destination_outside_selected_region(self):
        with self.client.session_transaction() as user_session:
            user_session["userid"] = "test-user"

        response = self.client.post(
            "/api/itinerary",
            json={
                "days": 3,
                "state": "Uttarakhand",
                "tripType": "balanced",
                "requiredDestinationIds": ["kashi"],
                "origin": {
                    "name": "Dehradun, Uttarakhand, India",
                    "coordinates": [30.3165, 78.0322],
                },
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("match the selected region", response.get_json()["error"])

    def test_route_estimate_reports_unavailable_without_provider_configuration(self):
        with self.client.session_transaction() as user_session:
            user_session["userid"] = "test-user"
        with patch.dict(os.environ, {"GOOGLE_MAPS_SERVER_KEY": ""}):
            response = self.client.post(
                "/api/travel-data",
                json={
                    "origin": {
                        "name": "Chennai Central, Chennai, Tamil Nadu, India",
                        "coordinates": [13.0827, 80.2707],
                    },
                    "destinations": [
                        {
                            "coordinates": [25.3109, 82.9739],
                        }
                    ],
                },
            )

        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["routeEstimate"]["status"], "unavailable")
        self.assertIsNone(result["routeEstimate"]["distanceMeters"])
        self.assertTrue(result["warnings"])

    def test_route_estimate_uses_selected_origin_and_exposes_provider_geometry(self):
        with self.client.session_transaction() as user_session:
            user_session["userid"] = "test-user"
        with patch.dict(os.environ, {"GOOGLE_MAPS_SERVER_KEY": "test-only"}):
            with patch.object(
                yatra.requests,
                "post",
                return_value=MockRoutesResponse(),
            ) as provider:
                response = self.client.post(
                    "/api/travel-data",
                    json={
                        "origin": {
                            "name": "Chennai Central, India",
                            "coordinates": [13.0827, 80.2707],
                        },
                        "destinations": [
                            {"coordinates": [25.3109, 82.9739]},
                        ],
                    },
                )

        self.assertEqual(response.status_code, 200)
        estimate = response.get_json()["routeEstimate"]
        self.assertEqual(estimate["status"], "available")
        self.assertEqual(estimate["distanceMeters"], 121000)
        self.assertEqual(estimate["legs"][0]["duration"], "8100s")
        self.assertEqual(estimate["encodedPolyline"], "mock-road-geometry")
        self.assertEqual(
            provider.call_args.kwargs["json"]["origin"]["location"]["latLng"],
            {"latitude": 13.0827, "longitude": 80.2707},
        )

    def test_route_estimate_failure_is_explicit_and_does_not_hide_plan_data(self):
        with self.client.session_transaction() as user_session:
            user_session["userid"] = "test-user"
        with patch.dict(os.environ, {"GOOGLE_MAPS_SERVER_KEY": "test-only"}):
            with patch.object(
                yatra.requests,
                "post",
                side_effect=yatra.requests.Timeout,
            ):
                response = self.client.post(
                    "/api/travel-data",
                    json={
                        "origin": {
                            "name": "Chennai Central, India",
                            "coordinates": [13.0827, 80.2707],
                        },
                        "destinations": [
                            {"coordinates": [25.3109, 82.9739]},
                        ],
                    },
                )

        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["routeEstimate"]["status"], "error")
        self.assertIsNone(result["routeEstimate"]["distanceMeters"])
        self.assertTrue(result["warnings"])

    def test_itinerary_rejects_unknown_region_for_signed_in_user(self):
        with self.client.session_transaction() as user_session:
            user_session["userid"] = "test-user"

        response = self.client.post(
            "/api/itinerary",
            json={"days": 3, "state": "Unknown Region", "tripType": "balanced"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("valid destination region", response.get_json()["error"])

    def test_story_uses_server_config_and_returns_disclaimer(self):
        with self.client.session_transaction() as user_session:
            user_session["userid"] = "test-user"
        with patch.dict(os.environ, {"RADOX_API_KEY": "test-only"}):
            with patch.object(yatra.requests, "post", return_value=MockProviderResponse()) as provider:
                response = self.client.post(
                    "/api/temple-story",
                    json={"destinationId": "kashi"},
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["story"], "A test story.")
        self.assertIn("not a verified temple guide", response.get_json()["disclaimer"])
        self.assertEqual(
            provider.call_args.args[0],
            "https://radoxai.com/v1/chat/completions",
        )
        self.assertEqual(
            provider.call_args.kwargs["json"]["model"],
            "gemini-3.7-flash",
        )

    def test_story_rejects_non_temple_destinations(self):
        with self.client.session_transaction() as user_session:
            user_session["userid"] = "test-user"
        for destination_id in ("sarnath", "goldentemple", "basilica"):
            with self.subTest(destination_id=destination_id):
                response = self.client.post(
                    "/api/temple-story",
                    json={"destinationId": destination_id},
                )
                self.assertEqual(response.status_code, 400)

    def test_health_fails_when_mysql_is_not_configured(self):
        variables = {
            "MYSQL_HOST": "",
            "MYSQLHOST": "",
            "MYSQL_DATABASE": "",
            "MYSQLDATABASE": "",
            "MYSQL_USER": "",
            "MYSQLUSER": "",
        }
        with patch.dict(os.environ, variables):
            response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 503)

    def test_email_sender_reports_missing_smtp_configuration(self):
        variables = {
            "SMTP_HOST": "",
            "SMTP_USERNAME": "",
            "SMTP_PASSWORD": "",
            "SMTP_FROM": "",
        }
        with patch.dict(os.environ, variables):
            with self.assertRaises(EmailDeliveryError):
                send_mail("user@example.com", "Test", "Test")

    def test_email_sender_reports_invalid_smtp_port(self):
        variables = {
            "SMTP_HOST": "smtp.example.com",
            "SMTP_PORT": "not-a-port",
            "SMTP_USERNAME": "user@example.com",
            "SMTP_PASSWORD": "test-password",
            "SMTP_FROM": "sender@example.com",
        }
        with patch.dict(os.environ, variables):
            with self.assertRaisesRegex(EmailDeliveryError, "SMTP port is invalid"):
                send_mail("recipient@example.com", "Test", "Test")


if __name__ == "__main__":
    unittest.main()
