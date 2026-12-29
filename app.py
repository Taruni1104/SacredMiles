import hashlib
import hmac
import json
import math
import os
import subprocess
import re
import secrets
import sys
import threading
import time
import uuid
from collections import OrderedDict
from decimal import Decimal, InvalidOperation
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal, TypedDict
from urllib.parse import urlparse

import requests
from flask import Flask, jsonify, request, send_from_directory, session
from flask_cors import CORS
from dotenv import load_dotenv
from werkzeug.middleware.proxy_fix import ProxyFix
from cmail import EmailDeliveryError, relay_mode, send_otp, validate_relay_configuration
from otp import genotp
from flask_bcrypt import Bcrypt

load_dotenv(Path(__file__).resolve().parent / ".env")

from db import DatabaseConfigurationError, db_cursor, get_connection, get_mysql_setting, mysql
from destination_media import episode_segments, render_episode


DESTINATIONS = [
    {"id": "kashi", "name": "Kashi Vishwanath (Varanasi)", "state": "Uttar Pradesh", "type": "temple", "time_needed": 1, "lat": 25.3109, "lng": 82.9739, "description": "One of the 12 Jyotirlingas, the spiritual heart of India."},
    {"id": "sarnath", "name": "Sarnath", "state": "Uttar Pradesh", "type": "sightseeing", "time_needed": 0.5, "lat": 25.3762, "lng": 83.0227, "description": "Where Lord Buddha preached his first sermon."},
    {"id": "ayodhya", "name": "Ram Janmabhoomi (Ayodhya)", "state": "Uttar Pradesh", "type": "temple", "time_needed": 1, "lat": 26.7922, "lng": 82.1998, "description": "The birthplace of Lord Rama."},
    {"id": "mathura", "name": "Krishna Janmabhoomi (Mathura)", "state": "Uttar Pradesh", "type": "temple", "time_needed": 0.5, "lat": 27.4924, "lng": 77.6737, "description": "The birthplace of Lord Krishna."},
    {"id": "haridwar", "name": "Har Ki Pauri (Haridwar)", "state": "Uttarakhand", "type": "temple", "time_needed": 1, "lat": 29.9457, "lng": 78.1642, "description": "Famous for the Ganga Aarti and Kumbh Mela."},
    {"id": "rishikesh", "name": "Rishikesh", "state": "Uttarakhand", "type": "sightseeing", "time_needed": 1, "lat": 30.0869, "lng": 78.2676, "description": "Yoga capital of the world, suspension bridges."},
    {"id": "kedarnath", "name": "Kedarnath", "state": "Uttarakhand", "type": "temple", "time_needed": 2, "lat": 30.7352, "lng": 79.0669, "description": "One of the Chardham, dedicated to Lord Shiva."},
    {"id": "puri", "name": "Jagannath Temple (Puri)", "state": "Odisha", "type": "temple", "time_needed": 1, "lat": 19.8135, "lng": 85.8312, "description": "Char Dham site, famous for Rath Yatra."},
    {"id": "konark", "name": "Sun Temple (Konark)", "state": "Odisha", "type": "sightseeing", "time_needed": 0.5, "lat": 19.8876, "lng": 86.0945, "description": "13th-century Sun Temple, a UNESCO World Heritage Site."},
    {"id": "rameswaram", "name": "Ramanathaswamy (Rameswaram)", "state": "Tamil Nadu", "type": "temple", "time_needed": 1, "lat": 9.2876, "lng": 79.3129, "description": "Jyotirlinga where Lord Rama worshipped Shiva."},
    {"id": "madurai", "name": "Meenakshi Amman (Madurai)", "state": "Tamil Nadu", "type": "temple", "time_needed": 0.5, "lat": 9.9195, "lng": 78.1193, "description": "Historic temple known for its towering gopurams."},
    {"id": "kanyakumari", "name": "Vivekananda Rock (Kanyakumari)", "state": "Tamil Nadu", "type": "sightseeing", "time_needed": 0.5, "lat": 8.0780, "lng": 77.5550, "description": "Southernmost tip of mainland India."},
    {"id": "tirupati", "name": "Tirumala Venkateswara (Tirupati)", "state": "Andhra Pradesh", "type": "temple", "time_needed": 1, "lat": 13.6288, "lng": 79.4192, "description": "Richest and most visited temple in the world."},
    {"id": "srisailam", "name": "Mallikarjuna (Srisailam)", "state": "Andhra Pradesh", "type": "temple", "time_needed": 1, "lat": 16.0750, "lng": 78.8687, "description": "Jyotirlinga situated on the banks of Krishna river."},
    {"id": "shirdi", "name": "Sai Baba Temple (Shirdi)", "state": "Maharashtra", "type": "temple", "time_needed": 1, "lat": 19.7668, "lng": 74.4754, "description": "Major pilgrimage site of Sai Baba."},
    {"id": "trimbakeshwar", "name": "Trimbakeshwar", "state": "Maharashtra", "type": "temple", "time_needed": 0.5, "lat": 19.9439, "lng": 73.5352, "description": "Jyotirlinga near Nashik, source of Godavari river."},
    {"id": "dwarka", "name": "Dwarkadhish (Dwarka)", "state": "Gujarat", "type": "temple", "time_needed": 1, "lat": 22.2442, "lng": 68.9685, "description": "Ancient kingdom of Lord Krishna, Char Dham site."},
    {"id": "somnath", "name": "Somnath", "state": "Gujarat", "type": "temple", "time_needed": 0.5, "lat": 20.8880, "lng": 70.4012, "description": "First among the twelve Aadi Jyotirlingas."},
    {"id": "padmanabhaswamy", "name": "Padmanabhaswamy Temple (Thiruvananthapuram)", "state": "Kerala", "type": "temple", "time_needed": 1, "lat": 8.4828, "lng": 76.9436, "description": "Richest temple in the world, dedicated to Lord Vishnu."},
    {"id": "guruvayur", "name": "Guruvayur Temple", "state": "Kerala", "type": "temple", "time_needed": 0.5, "lat": 10.5946, "lng": 76.0396, "description": "Important Krishna temple often called Bhuloka Vaikunta."},
    {"id": "hampi", "name": "Virupaksha Temple (Hampi)", "state": "Karnataka", "type": "temple", "time_needed": 1, "lat": 15.3350, "lng": 76.4600, "description": "UNESCO World Heritage site, capital of Vijayanagara Empire."},
    {"id": "mysore", "name": "Mysore Palace", "state": "Karnataka", "type": "sightseeing", "time_needed": 1, "lat": 12.3051, "lng": 76.6551, "description": "Historical palace and royal residence of the Wadiyar dynasty."},
    {"id": "udupi", "name": "Udupi Sri Krishna Matha", "state": "Karnataka", "type": "temple", "time_needed": 0.5, "lat": 13.3409, "lng": 74.7421, "description": "Famous Hindu temple dedicated to Lord Krishna."},
    {"id": "pushkar", "name": "Brahma Temple (Pushkar)", "state": "Rajasthan", "type": "temple", "time_needed": 0.5, "lat": 26.4880, "lng": 74.5510, "description": "One of the very few temples dedicated to Lord Brahma."},
    {"id": "jaipur", "name": "Birla Mandir (Jaipur)", "state": "Rajasthan", "type": "temple", "time_needed": 0.5, "lat": 26.8920, "lng": 75.8150, "description": "Modern Lakshmi Narayan temple made of white marble."},
    {"id": "udaipur", "name": "City Palace (Udaipur)", "state": "Rajasthan", "type": "sightseeing", "time_needed": 1, "lat": 24.5764, "lng": 73.6835, "description": "Massive palace complex on the banks of Lake Pichola."},
    {"id": "mahakaleshwar", "name": "Mahakaleshwar (Ujjain)", "state": "Madhya Pradesh", "type": "temple", "time_needed": 1, "lat": 23.1848, "lng": 75.7677, "description": "Jyotirlinga known for its Bhasma Aarti."},
    {"id": "khajuraho", "name": "Khajuraho Group of Monuments", "state": "Madhya Pradesh", "type": "sightseeing", "time_needed": 1, "lat": 24.8510, "lng": 79.9213, "description": "UNESCO site famous for Nagara-style architectural symbolism."},
    {"id": "kalighat", "name": "Kalighat Kali Temple (Kolkata)", "state": "West Bengal", "type": "temple", "time_needed": 1, "lat": 22.5204, "lng": 88.3411, "description": "One of the 51 Shakti Peethas."},
    {"id": "dakshineswar", "name": "Dakshineswar Kali Temple", "state": "West Bengal", "type": "temple", "time_needed": 1, "lat": 22.6565, "lng": 88.3582, "description": "Famous temple built by Rani Rashmoni."},
    {"id": "goldentemple", "name": "Golden Temple (Amritsar)", "state": "Punjab", "type": "temple", "time_needed": 1, "lat": 31.6200, "lng": 74.8765, "description": "Holiest Gurdwara of Sikhism, also known as Harmandir Sahib."},
    {"id": "vaishnodevi", "name": "Vaishno Devi (Katra)", "state": "Jammu & Kashmir", "type": "temple", "time_needed": 2, "lat": 33.0308, "lng": 74.9490, "description": "Holy cave shrine of Mata Vaishno Devi."},
    {"id": "kamakhya", "name": "Kamakhya Temple (Guwahati)", "state": "Assam", "type": "temple", "time_needed": 1, "lat": 26.1664, "lng": 91.7067, "description": "One of the oldest Shakti Peethas."},
    {"id": "basilica", "name": "Basilica of Bom Jesus", "state": "Goa", "type": "sightseeing", "time_needed": 0.5, "lat": 15.5009, "lng": 73.9116, "description": "UNESCO Heritage site holding the remains of St. Francis Xavier."},
    {"id": "shantadurga", "name": "Shanta Durga Temple", "state": "Goa", "type": "temple", "time_needed": 0.5, "lat": 15.3942, "lng": 73.9856, "description": "Dedicated to Shantadurga, the goddess who mediates between Vishnu and Shiva."},
]

DESTINATION_TAXONOMY = {
    "kashi": ("hindu_temple", "Hindu", "pilgrimage", True),
    "sarnath": ("buddhist_site", "Buddhist", "pilgrimage", False),
    "ayodhya": ("hindu_temple", "Hindu", "pilgrimage", True),
    "mathura": ("hindu_temple", "Hindu", "pilgrimage", True),
    "haridwar": ("ghat", "Hindu", "pilgrimage", False),
    "rishikesh": ("spiritual_destination", "Not classified", "pilgrimage", False),
    "kedarnath": ("hindu_temple", "Hindu", "pilgrimage", True),
    "puri": ("hindu_temple", "Hindu", "pilgrimage", True),
    "konark": ("heritage_temple", "Hindu", "pilgrimage", True),
    "rameswaram": ("hindu_temple", "Hindu", "pilgrimage", True),
    "madurai": ("hindu_temple", "Hindu", "pilgrimage", True),
    "kanyakumari": ("memorial", "Not classified", "culture", False),
    "tirupati": ("hindu_temple", "Hindu", "pilgrimage", True),
    "srisailam": ("hindu_temple", "Hindu", "pilgrimage", True),
    "shirdi": ("hindu_temple", "Hindu", "pilgrimage", True),
    "trimbakeshwar": ("hindu_temple", "Hindu", "pilgrimage", True),
    "dwarka": ("hindu_temple", "Hindu", "pilgrimage", True),
    "somnath": ("hindu_temple", "Hindu", "pilgrimage", True),
    "padmanabhaswamy": ("hindu_temple", "Hindu", "pilgrimage", True),
    "guruvayur": ("hindu_temple", "Hindu", "pilgrimage", True),
    "hampi": ("heritage_temple", "Hindu", "culture", True),
    "mysore": ("palace", "Cultural heritage", "culture", False),
    "udupi": ("hindu_temple", "Hindu", "pilgrimage", True),
    "pushkar": ("hindu_temple", "Hindu", "pilgrimage", True),
    "jaipur": ("hindu_temple", "Hindu", "pilgrimage", True),
    "udaipur": ("palace", "Cultural heritage", "culture", False),
    "mahakaleshwar": ("hindu_temple", "Hindu", "pilgrimage", True),
    "khajuraho": ("heritage_complex", "Hindu and Jain heritage", "culture", False),
    "kalighat": ("hindu_temple", "Hindu", "pilgrimage", True),
    "dakshineswar": ("hindu_temple", "Hindu", "pilgrimage", True),
    "goldentemple": ("sikh_gurdwara", "Sikh", "pilgrimage", False),
    "vaishnodevi": ("hindu_shrine", "Hindu", "pilgrimage", False),
    "kamakhya": ("hindu_temple", "Hindu", "pilgrimage", True),
    "basilica": ("christian_basilica", "Christian", "pilgrimage", False),
    "shantadurga": ("hindu_temple", "Hindu", "pilgrimage", True),
}

if set(DESTINATION_TAXONOMY) != {destination["id"] for destination in DESTINATIONS}:
    raise RuntimeError("Every catalogue destination must have an explicit taxonomy entry.")

for destination in DESTINATIONS:
    site_type, tradition, planning_category, story_eligible = DESTINATION_TAXONOMY[destination["id"]]
    destination.pop("type", None)
    destination.update({
        "siteType": site_type,
        "tradition": tradition,
        "planningCategory": planning_category,
        "storyEligible": story_eligible,
        "taxonomyStatus": "provisional",
        "content": {
            "descriptionStatus": "unverified",
            "historicalBackground": None,
            "religiousSignificance": None,
            "legendsAndTraditions": None,
            "visitorInformation": {"status": "not_verified", "summary": None, "sourceIds": []},
            "travelInformation": {"status": "not_verified", "summary": None, "sourceIds": []},
            "nearbyAttractions": [],
            "images": {"status": "no_rights_reviewed_assets", "main": None, "gallery": []},
            "sources": [],
            "verification": {"status": "needs_review", "reviewedAt": None},
        },
    })

PlanRouteStatus = Literal["not_requested", "available", "partial", "unavailable", "error"]


class PlanOrigin(TypedDict):
    name: str
    coordinates: list[float]
    source: str
    retrievedAt: str | None


class PlanDestination(TypedDict):
    destinationId: str
    name: str
    state: str
    coordinates: list[float]


class PlanActivity(TypedDict):
    activity: str
    type: str


class PlanDay(TypedDict):
    day: int
    location: str
    destinationId: str
    state: str
    coordinates: list[float]
    description: str
    activities: list[PlanActivity]


class PlanLeg(TypedDict):
    sequence: int
    origin: PlanOrigin | PlanDestination
    destination: PlanDestination
    straightLineDistanceKm: int
    roadDistanceKm: float | None
    travelDuration: str | None
    estimateStatus: Literal["approximate"]
    estimateSource: str
    roadDistanceMeters: float | None
    roadDuration: str | None
    roadEstimateSource: str | None
    roadEstimateRetrievedAt: str | None


class PlanProviderLeg(TypedDict):
    sequence: int
    distanceMeters: float | None
    duration: str | None


class PlanRouteEstimate(TypedDict):
    status: PlanRouteStatus
    provider: str
    retrievedAt: str | None
    distanceMeters: float | None
    duration: str | None
    encodedPolyline: str | None
    legs: list[PlanProviderLeg]


class PlanScope(TypedDict):
    state: str
    tripType: Literal["pilgrimage", "sightseeing", "balanced"]
    requiredDestinationIds: list[str]


class PlanDuration(TypedDict):
    requestedDays: int
    plannedDays: int
    unassignedDays: int


class PlanTravelDates(TypedDict):
    status: Literal["not_selected", "selected"]
    startDate: str | None
    endDate: str | None


class PlanFeasibility(TypedDict):
    status: Literal["unverified"]
    reason: str


class PlanContract(TypedDict):
    schemaVersion: Literal[1]
    planId: str
    createdAt: str
    origin: PlanOrigin
    scope: PlanScope
    duration: PlanDuration
    travelDates: PlanTravelDates
    stops: list[PlanDestination]
    days: list[PlanDay]
    legs: list[PlanLeg]
    routeEstimate: PlanRouteEstimate
    feasibility: PlanFeasibility
    warnings: list[str]


TRIP_TYPES = [
    {"id": "pilgrimage", "title": "Pilgrimage Focused", "description": "Deep spiritual immersion with priority on temple darshans and rituals.", "icon": "Om", "color": "#b89a60"},
    {"id": "sightseeing", "title": "Sightseeing & Culture", "description": "Explore the history, architecture, and local culture alongside temples.", "icon": "Camera", "color": "#214c40"},
    {"id": "balanced", "title": "Balanced Journey", "description": "The perfect blend of spiritual visits and relaxing exploration.", "icon": "Scale", "color": "#163b32"},
]

DIST = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=str(DIST / "dist"), static_url_path="/_yatra_assets_unused")
PUBLIC_DEMO = os.getenv("SACREDMILES_PUBLIC_DEMO", "").lower() in ("1", "true", "yes")
auth_secret = os.getenv("AUTH_SECRET")
if os.getenv("FLASK_ENV") == "production" and (not auth_secret or len(auth_secret) < 32):
    raise RuntimeError("Set AUTH_SECRET to a random value of at least 32 characters in production.")
if os.getenv("FLASK_ENV") == "production":
    required_production_settings = ("CORS_ORIGINS",)
    if not PUBLIC_DEMO:
        if relay_mode():
            required_production_settings += ("EMAIL_RELAY_URL", "EMAIL_RELAY_PRIVATE_KEY")
        else:
            required_production_settings += ("SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM")
    missing_production_settings = [
        setting for setting in required_production_settings if not os.getenv(setting)
    ]
    if not PUBLIC_DEMO:
        missing_production_settings.extend(
            name for name in ("MYSQL_HOST", "MYSQL_DATABASE", "MYSQL_USER", "MYSQL_PASSWORD")
            if not get_mysql_setting(name)
        )
    if missing_production_settings:
        raise RuntimeError(
            "Missing production settings: " + ", ".join(missing_production_settings)
        )
    if not PUBLIC_DEMO and relay_mode():
        validate_relay_configuration()
    if os.getenv("FLASK_DEBUG") == "1":
        raise RuntimeError("FLASK_DEBUG must not be enabled in production.")
app.secret_key = auth_secret or secrets.token_hex(32)
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=1)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("FLASK_ENV") == "production"
app.config["SESSION_REFRESH_EACH_REQUEST"] = False
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
try:
    trusted_proxy_count = int(os.getenv("TRUSTED_PROXY_COUNT", "0"))
except ValueError as error:
    raise RuntimeError("TRUSTED_PROXY_COUNT must be an integer from 0 to 5.") from error
if not 0 <= trusted_proxy_count <= 5:
    raise RuntimeError("TRUSTED_PROXY_COUNT must be an integer from 0 to 5.")
if trusted_proxy_count:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=trusted_proxy_count)
bcrypt = Bcrypt(app)
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]
if os.getenv("FLASK_ENV") == "production" and any(
    urlparse(origin).scheme != "https"
    or urlparse(origin).hostname in ("localhost", "127.0.0.1")
    for origin in CORS_ORIGINS
):
    raise RuntimeError("CORS_ORIGINS must contain only HTTPS production frontend origins.")
CORS(app, supports_credentials=True, origins=CORS_ORIGINS)

OTP_TTL_SECONDS = 300
OTP_MAX_ATTEMPTS = 5
OTP_RATE_WINDOW_SECONDS = 15 * 60
OTP_EMAIL_RATE_LIMIT = 3
OTP_EMAIL_COOLDOWN_SECONDS = 60
OTP_IP_RATE_LIMIT = 10
OTP_RATE_LIMIT_RETENTION_SECONDS = 24 * 60 * 60
NOMINATIM_ENDPOINT = os.getenv(
    "NOMINATIM_BASE_URL", "https://nominatim.openstreetmap.org/search"
)
NOMINATIM_USER_AGENT = os.getenv("NOMINATIM_USER_AGENT", "SacredMiles/0.1.0")
NOMINATIM_CACHE_TTL_SECONDS = 24 * 60 * 60
NOMINATIM_CACHE_MAX_ENTRIES = 256
_nominatim_cache = OrderedDict()
_nominatim_lock = threading.Lock()
_nominatim_last_request = 0.0

@app.errorhandler(DatabaseConfigurationError)
def handle_database_configuration_error(error):
    app.logger.error("Database configuration error: %s", error)
    return jsonify(error="Database service is not configured."), 503


if mysql is not None:
    @app.errorhandler(mysql.Error)
    def handle_database_error(error):
        app.logger.exception("Database request failed.")
        return jsonify(error="Database service is temporarily unavailable."), 503


def distance_between(first, second):
    earth_radius = 6371
    latitude_delta = math.radians(second["lat"] - first["lat"])
    longitude_delta = math.radians(second["lng"] - first["lng"])
    latitude = math.radians(first["lat"])
    next_latitude = math.radians(second["lat"])
    value = (
        math.sin(latitude_delta / 2) ** 2
        + math.sin(longitude_delta / 2) ** 2 * math.cos(latitude) * math.cos(next_latitude)
    )
    return round(earth_radius * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value)))


def validate_origin(origin: object) -> tuple[PlanOrigin | None, str | None]:
    if not isinstance(origin, dict):
        return None, "Search for and select a starting place."
    name = origin.get("name")
    coordinates = origin.get("coordinates")
    if not isinstance(name, str) or not name.strip() or len(name) > 300:
        return None, "Select a valid starting place."
    if not isinstance(coordinates, list) or len(coordinates) != 2:
        return None, "The selected starting place has invalid coordinates."
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in coordinates):
        return None, "The selected starting place has invalid coordinates."
    latitude, longitude = coordinates
    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not 6 <= latitude <= 38
        or not 68 <= longitude <= 98
    ):
        return None, "Choose a starting place within India."
    return {
        "name": name.strip(),
        "coordinates": [float(latitude), float(longitude)],
        "source": "User-provided coordinates" if origin.get("source") == "User-provided coordinates" else "OpenStreetMap Nominatim",
        "retrievedAt": origin.get("retrievedAt"),
    }, None


def search_nominatim(query):
    global _nominatim_last_request

    cache_key = hashlib.sha256(query.casefold().encode("utf-8")).hexdigest()
    now = time.time()
    with _nominatim_lock:
        cached = _nominatim_cache.get(cache_key)
        if cached and cached["expiresAt"] > now:
            _nominatim_cache.move_to_end(cache_key)
            return cached["results"]
        if cached:
            del _nominatim_cache[cache_key]

        elapsed = time.monotonic() - _nominatim_last_request
        if elapsed < 1:
            time.sleep(1 - elapsed)
        _nominatim_last_request = time.monotonic()
        response = requests.get(
            NOMINATIM_ENDPOINT,
            params={
                "q": query,
                "format": "jsonv2",
                "countrycodes": "in",
                "limit": 5,
                "addressdetails": 0,
            },
            headers={
                "User-Agent": NOMINATIM_USER_AGENT,
                "Accept": "application/json",
            },
            timeout=8,
        )
        response.raise_for_status()
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("The geocoding provider returned an invalid response.")

        results = []
        for row in rows:
            try:
                latitude = float(row["lat"])
                longitude = float(row["lon"])
                name = str(row["display_name"]).strip()
            except (KeyError, TypeError, ValueError):
                continue
            if (
                not name
                or not math.isfinite(latitude)
                or not math.isfinite(longitude)
                or not 6 <= latitude <= 38
                or not 68 <= longitude <= 98
            ):
                continue
            results.append({
                "name": name[:300],
                "coordinates": [latitude, longitude],
                "source": "OpenStreetMap Nominatim",
            })

        _nominatim_cache[cache_key] = {
            "results": results,
            "expiresAt": now + NOMINATIM_CACHE_TTL_SECONDS,
        }
        _nominatim_cache.move_to_end(cache_key)
        while len(_nominatim_cache) > NOMINATIM_CACHE_MAX_ENTRIES:
            _nominatim_cache.popitem(last=False)
        return results


def generate_itinerary(
    days: int,
    state: str,
    trip_type: str,
    origin: PlanOrigin,
    required_destination_ids: list[str] | None = None,
    start_date: str | None = None,
) -> PlanContract:
    day_count = max(3, min(48, int(days)))
    filtered = [item.copy() for item in DESTINATIONS]
    if state and state != "All India":
        filtered = [item for item in filtered if item["state"] == state]
    preferred_category = (
        "pilgrimage" if trip_type == "pilgrimage"
        else "culture" if trip_type == "sightseeing"
        else None
    )
    current = {
        "name": origin["name"],
        "lat": origin["coordinates"][0],
        "lng": origin["coordinates"][1],
    }
    candidates_by_id = {item["id"]: item for item in filtered}
    remaining_required = [
        candidates_by_id[destination_id]
        for destination_id in required_destination_ids or []
    ]
    for destination in remaining_required:
        filtered.remove(destination)

    selected = []
    while remaining_required and len(selected) < day_count:
        remaining_required.sort(key=lambda item: distance_between(current, item))
        destination = remaining_required.pop(0)
        selected.append(destination)
        current = destination
    while filtered and len(selected) < day_count:
        filtered.sort(
            key=lambda item: (
                0 if preferred_category and item["planningCategory"] == preferred_category else 10000
            ) + distance_between(current, item)
        )
        destination = filtered.pop(0)
        selected.append(destination)
        current = destination

    plan_id = str(uuid.uuid4())
    generated_at = datetime.now(timezone.utc).isoformat()
    days_output = []
    legs = []
    current: PlanOrigin | PlanDestination = origin
    for index, destination in enumerate(selected):
        distance = distance_between(
            {"lat": current["coordinates"][0], "lng": current["coordinates"][1]},
            destination,
        )
        destination_summary = {
            "destinationId": destination["id"],
            "name": destination["name"],
            "state": destination["state"],
            "coordinates": [destination["lat"], destination["lng"]],
        }
        # Conservative scenario for planning only: not a road route or scheduled ETA.
        travel_hours = round(distance * 1.3 / 40, 1)
        travel_note = ("Long travel leg: reserve this day for travel/rest and confirm whether a visit is feasible." if travel_hours > 6 else "Allow the rest of the day for the visit, subject to actual travel and opening hours.")
        legs.append({
            "sequence": index + 1,
            "origin": current,
            "destination": destination_summary,
            "straightLineDistanceKm": distance,
            "roadDistanceKm": None,
            "travelDuration": None,
            "planningTravelHours": travel_hours,
            "estimateStatus": "approximate",
            "estimateSource": "Great-circle distance between catalogue coordinates",
            "roadDistanceMeters": None,
            "roadDuration": None,
            "roadEstimateSource": None,
            "roadEstimateRetrievedAt": None,
        })
        days_output.append({
            "day": index + 1,
            "date": (datetime.strptime(start_date, "%Y-%m-%d").date() + timedelta(days=index)).isoformat() if start_date else None,
            "location": destination["name"],
            "destinationId": destination["id"],
            "state": destination["state"],
            "coordinates": [destination["lat"], destination["lng"]],
            "description": destination["description"],
            "activities": [
                {
                    "activity": f"Approx. straight-line distance: {distance} km. Planning allowance: {travel_hours:g} hours (1.3× direct distance at 40 km/h, not a verified ETA). {travel_note}",
                    "type": "travel",
                },
                {
                    "activity": "Rest or refresh; no accommodation is selected by this draft.",
                    "type": "experience",
                },
                {
                    "activity": f'Optional visit to {destination["name"]} if travel permits; opening hours and visit duration are not verified.' if travel_hours > 6 else f'Visit {destination["name"]}; opening hours and visit duration are not verified.',
                    "type": "darshan" if destination["siteType"] in ("hindu_temple", "heritage_temple") else "visit",
                },
                {
                    "activity": "Meal and rest period; timing is not scheduled.",
                    "type": "meal",
                },
            ],
        })
        current = destination_summary

    unassigned_days = day_count - len(days_output)
    warnings = [
        "Destination descriptions and taxonomy are provisional and have not been source-reviewed.",
        "Stop order uses straight-line distance, not road-network routing.",
        "Visit duration, opening hours, transport schedules, accommodation, costs, and return travel are not verified. Travel-time planning allowances use 1.3× direct distance at 40 km/h; they are not route estimates.",
    ]
    if unassigned_days:
        warnings.append(
            f"{unassigned_days} requested day(s) have no assigned destination; no filler days were generated."
        )
    return {
        "schemaVersion": 1,
        "planId": plan_id,
        "createdAt": generated_at,
        "origin": origin,
        "scope": {
            "state": state,
            "tripType": trip_type,
            "requiredDestinationIds": required_destination_ids or [],
        },
        "duration": {
            "requestedDays": day_count,
            "plannedDays": len(days_output),
            "unassignedDays": unassigned_days,
        },
        "travelDates": {
            "status": "selected" if start_date else "not_selected",
            "startDate": start_date,
            "endDate": (datetime.strptime(start_date, "%Y-%m-%d").date() + timedelta(days=day_count - 1)).isoformat() if start_date else None,
        },
        "stops": [
            {
                "destinationId": item["id"],
                "name": item["name"],
                "state": item["state"],
                "coordinates": [item["lat"], item["lng"]],
            }
            for item in selected
        ],
        "days": days_output,
        "legs": legs,
        "routeEstimate": {
            "status": "not_requested",
            "provider": "Google Routes",
            "retrievedAt": None,
            "distanceMeters": None,
            "duration": None,
            "encodedPolyline": None,
            "legs": [],
        },
        "feasibility": {
            "status": "unverified",
            "reason": "No road-time, opening-hours, visit-duration, schedule, or accommodation data is used.",
        },
        "warnings": warnings,
    }


PUBLIC_DEMO_ENDPOINTS = frozenset({
    "health", "public_config", "destinations", "trip_types", "geocode_origin",
    "itinerary_preview", "auth_session", "logout", "destination_media_metadata", "destination_media_file", "spa", None,
})


@app.before_request
def restrict_public_demo():
    if PUBLIC_DEMO and request.endpoint not in PUBLIC_DEMO_ENDPOINTS:
        return jsonify(error="Account and database features are not enabled in this public demo."), 503


@app.get("/api/config")
def public_config():
    return jsonify(publicDemo=PUBLIC_DEMO, accountFeatures=not PUBLIC_DEMO)


@app.get("/api/health")
def health():
    if PUBLIC_DEMO:
        return jsonify(status="ok", service="sacredmiles-api", mode="public-demo")
    with db_cursor() as (_, cursor):
        cursor.execute("SELECT 1")
    return jsonify(status="ok", service="sacredmiles-api", mode="full")


@app.get("/api/destinations")
def destinations():
    return jsonify(DESTINATIONS)


@app.get("/api/destination-media/<destination_id>")
def destination_media_metadata(destination_id):
    destination = next((item for item in DESTINATIONS if item["id"] == destination_id), None)
    if destination is None:
        return jsonify(error="Destination not found."), 404
    return jsonify(
        title=destination["name"], source="Provisional SacredMiles catalogue",
        disclaimer="Synthetic narration and original illustrative cards, not official photography or verified history.",
        sections=[{"title": title, "text": text} for title, text in episode_segments(destination)],
        audio=f"/api/destination-media/{destination_id}/audio.mp3",
        video=f"/api/destination-media/{destination_id}/video.mp4",
        captions=f"/api/destination-media/{destination_id}/captions.vtt",
        poster=f"/api/destination-media/{destination_id}/poster.png",
    )


@app.get("/api/destination-media/<destination_id>/<filename>")
def destination_media_file(destination_id, filename):
    destination = next((item for item in DESTINATIONS if item["id"] == destination_id), None)
    if destination is None or filename not in {"audio.mp3", "video.mp4", "captions.vtt", "poster.png"}:
        return jsonify(error="Media not found."), 404
    try:
        directory = render_episode(destination)
    except (RuntimeError, OSError, subprocess.SubprocessError):
        app.logger.exception("Destination media rendering failed.")
        return jsonify(error="Story media is temporarily unavailable. Please try again."), 503
    mimetypes = {"audio.mp3": "audio/mpeg", "video.mp4": "video/mp4",
                 "captions.vtt": "text/vtt", "poster.png": "image/png"}
    return send_from_directory(directory, filename, conditional=True,
                               mimetype=mimetypes[filename], max_age=86400)


@app.get("/api/trip-types")
def trip_types():
    return jsonify(TRIP_TYPES)


@app.post("/api/geocode-origin")
def geocode_origin():
    body = json_body()
    query = body.get("query")
    if not isinstance(query, str):
        return jsonify(error="Enter a town, station, airport, or public landmark."), 400
    query = " ".join(query.split())
    if len(query) < 3 or len(query) > 200:
        return jsonify(error="Search text must be between 3 and 200 characters."), 400

    endpoint = urlparse(NOMINATIM_ENDPOINT)
    if endpoint.scheme != "https" or not endpoint.netloc:
        return jsonify(error="Place search is not configured for a secure provider."), 503
    if not NOMINATIM_USER_AGENT.strip():
        return jsonify(error="Place search is not configured with an application identifier."), 503

    try:
        results = search_nominatim(query)
    except (requests.RequestException, ValueError):
        return jsonify(error="Place search is temporarily unavailable. Please try again later."), 503
    if not results:
        return jsonify(error="No matching place was found in India. Try a nearby town or landmark."), 404
    return jsonify(
        results=results,
        source="OpenStreetMap Nominatim",
        retrievedAt=datetime.now(timezone.utc).isoformat(),
        attribution="© OpenStreetMap contributors",
        attributionUrl="https://www.openstreetmap.org/copyright",
    )


def login_required_response():
    if not session.get("userid"):
        return jsonify(status="failed", message="Please log in to use this feature."), 401
    return None


def json_body():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def itinerary_options_error(state, trip_type):
    states = {item["state"] for item in DESTINATIONS}
    trip_types = {item["id"] for item in TRIP_TYPES}
    if not isinstance(state, str) or (state != "All India" and state not in states):
        return "Select a valid destination region."
    if not isinstance(trip_type, str) or trip_type not in trip_types:
        return "Select a valid travel preference."
    return None


def required_destinations_error(state, destination_ids, days):
    if not isinstance(destination_ids, list) or len(destination_ids) > len(DESTINATIONS):
        return "Required destinations must be a list of known places."
    if any(not isinstance(destination_id, str) for destination_id in destination_ids):
        return "Required destinations must use valid place IDs."
    if len(destination_ids) != len(set(destination_ids)):
        return "A required destination can only be selected once."
    destinations_by_id = {item["id"]: item for item in DESTINATIONS}
    for destination_id in destination_ids:
        destination = destinations_by_id.get(destination_id)
        if not destination:
            return "One or more required destinations are not in the catalogue."
        if state != "All India" and destination["state"] != state:
            return "Required destinations must match the selected region."
    if len(destination_ids) > days:
        return "The trip duration is shorter than the number of required destinations."
    return None


def itinerary_days_and_date(body, default_days):
    raw_days = body.get("days", default_days)
    if isinstance(raw_days, bool) or not isinstance(raw_days, (int, str)) or (isinstance(raw_days, str) and not raw_days.isdecimal()):
        raise ValueError("days must be an integer.")
    days = int(raw_days)
    if not 3 <= days <= 48:
        raise ValueError("days must be between 3 and 48.")
    start_date = body.get("startDate") or None
    if start_date is not None:
        try:
            if not isinstance(start_date, str) or datetime.strptime(start_date, "%Y-%m-%d").date().isoformat() != start_date:
                raise ValueError
            if datetime.strptime(start_date, "%Y-%m-%d").year > 2099:
                raise ValueError
        except ValueError:
            raise ValueError("Enter a valid travel start date (YYYY-MM-DD).") from None
    return days, start_date


@app.post("/api/itinerary-preview")
def itinerary_preview():
    body = json_body()
    try:
        days, start_date = itinerary_days_and_date(body, 3)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    state = body.get("state", "All India")
    trip_type = body.get("tripType", "balanced")
    options_error = itinerary_options_error(state, trip_type)
    if options_error:
        return jsonify(error=options_error), 400
    origin, origin_error = validate_origin(body.get("origin"))
    if origin is None:
        return jsonify(error=origin_error or "Select a valid starting place."), 400
    required_ids = body.get("requiredDestinationIds", [])
    required_error = required_destinations_error(state, required_ids, days)
    if required_error:
        return jsonify(error=required_error), 400
    plan = generate_itinerary(days, state, trip_type, origin, required_ids, start_date)
    return jsonify(
        previewOnly=True,
        notice="Illustrative draft for your selected dates, duration and origin. Route feasibility and travel schedules are not verified.",
        plan=plan,
    )


@app.post("/api/itinerary")
def itinerary():
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    body = json_body()
    try:
        days, start_date = itinerary_days_and_date(body, 7)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    state = body.get("state", "All India")
    trip_type = body.get("tripType", "balanced")
    options_error = itinerary_options_error(state, trip_type)
    if options_error:
        return jsonify(error=options_error), 400
    origin, origin_error = validate_origin(body.get("origin"))
    if origin is None:
        return jsonify(error=origin_error or "Select a valid starting place."), 400
    required_ids = body.get("requiredDestinationIds", [])
    required_error = required_destinations_error(state, required_ids, days)
    if required_error:
        return jsonify(error=required_error), 400
    return jsonify(generate_itinerary(days, state, trip_type, origin, required_ids, start_date))


def saved_plan_error(plan):
    if not isinstance(plan, dict) or plan.get("schemaVersion") != 1:
        return "A supported version 1 itinerary is required."
    plan_id = plan.get("planId")
    try:
        uuid.UUID(plan_id)
    except (AttributeError, TypeError, ValueError):
        return "The itinerary must have a valid plan ID."
    origin, origin_error = validate_origin(plan.get("origin"))
    if origin is None:
        return origin_error or "The itinerary must have a valid starting place."

    scope = plan.get("scope")
    duration = plan.get("duration")
    if not isinstance(scope, dict) or not isinstance(duration, dict):
        return "The itinerary scope and duration are required."
    state = scope.get("state")
    trip_type = scope.get("tripType")
    options_error = itinerary_options_error(state, trip_type)
    if options_error:
        return options_error
    requested_days = duration.get("requestedDays")
    planned_days = duration.get("plannedDays")
    unassigned_days = duration.get("unassignedDays")
    if any(isinstance(value, bool) or not isinstance(value, int) for value in (requested_days, planned_days, unassigned_days)):
        return "The itinerary duration must contain integer day counts."
    if not 3 <= requested_days <= 48 or not 1 <= planned_days <= requested_days:
        return "The itinerary duration is invalid."
    if unassigned_days != requested_days - planned_days:
        return "The itinerary duration totals are inconsistent."

    required_ids = scope.get("requiredDestinationIds")
    required_error = required_destinations_error(state, required_ids, requested_days)
    if required_error:
        return required_error
    stops = plan.get("stops")
    days = plan.get("days")
    if not isinstance(stops, list) or not isinstance(days, list) or len(stops) != planned_days or len(days) != planned_days:
        return "The itinerary stops do not match its planned duration."
    legs = plan.get("legs")
    warnings = plan.get("warnings")
    route_estimate = plan.get("routeEstimate")
    if not isinstance(legs, list) or len(legs) != planned_days:
        return "The itinerary legs do not match its planned duration."
    if any(not isinstance(leg, dict) for leg in legs):
        return "The itinerary legs are invalid."
    if not isinstance(warnings, list) or any(not isinstance(item, str) for item in warnings):
        return "The itinerary warnings are invalid."
    if not isinstance(route_estimate, dict) or route_estimate.get("status") not in {
        "not_requested", "available", "partial", "unavailable", "error"
    }:
        return "The itinerary route-estimate status is invalid."
    if not isinstance(route_estimate.get("legs"), list):
        return "The itinerary route-estimate legs are invalid."
    polyline = route_estimate.get("encodedPolyline")
    if polyline is not None and (not isinstance(polyline, str) or len(polyline) > 1_000_000):
        return "The itinerary route geometry is invalid."
    destinations_by_id = {item["id"]: item for item in DESTINATIONS}
    stop_ids = []
    for stop, day in zip(stops, days):
        if not isinstance(stop, dict) or not isinstance(day, dict):
            return "Each itinerary stop and day must be an object."
        destination_id = stop.get("destinationId")
        if not isinstance(destination_id, str):
            return "The itinerary contains a destination that is not in the catalogue."
        destination = destinations_by_id.get(destination_id)
        if not destination or day.get("destinationId") != destination_id:
            return "The itinerary contains a destination that is not in the catalogue."
        if state != "All India" and destination["state"] != state:
            return "All itinerary destinations must match the selected region."
        if (
            stop.get("name") != destination["name"]
            or stop.get("state") != destination["state"]
            or day.get("location") != destination["name"]
            or day.get("state") != destination["state"]
            or not isinstance(day.get("description"), str)
        ):
            return "Itinerary destination details must match the catalogue."
        activities = day.get("activities")
        if (
            not isinstance(activities, list)
            or any(
                not isinstance(activity, dict)
                or not isinstance(activity.get("activity"), str)
                or not isinstance(activity.get("type"), str)
                for activity in activities
            )
        ):
            return "The itinerary activities are invalid."
        stop_ids.append(destination_id)
        expected_coordinates = [destination["lat"], destination["lng"]]
        if stop.get("coordinates") != expected_coordinates or day.get("coordinates") != expected_coordinates:
            return "Itinerary destination coordinates must match the catalogue."
    if len(stop_ids) != len(set(stop_ids)) or not set(required_ids).issubset(stop_ids):
        return "The itinerary must preserve each required destination exactly once."
    return None


def saved_trip_payload_error(body):
    if not isinstance(body, dict):
        return "A saved trip object is required."
    name = body.get("name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 180:
        return "Trip name must be between 1 and 180 characters."
    plan = body.get("plan")
    plan_error = saved_plan_error(plan)
    if plan_error:
        return plan_error
    try:
        serialized_plan = json.dumps(plan, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        return "The itinerary contains values that cannot be saved."
    if len(serialized_plan) > 1_000_000:
        return "The itinerary is too large to save."
    return None


def serialize_saved_trip(row):
    plan = row["plan_data"]
    if isinstance(plan, str):
        plan = json.loads(plan)
    return {
        "id": str(row["id"]),
        "name": row["name"],
        "plan": plan,
        "days": plan["duration"]["requestedDays"],
        "state": plan["scope"]["state"],
        "tripType": plan["scope"]["tripType"],
        "itinerary": plan["days"],
        "createdAt": row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"]),
        "updatedAt": row["updated_at"].isoformat() if hasattr(row["updated_at"], "isoformat") else str(row["updated_at"]),
    }


@app.get("/api/saved-trips")
def list_saved_trips():
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT id, name, plan_data, created_at, updated_at
            FROM saved_trips
            WHERE user_id = %s
            ORDER BY updated_at DESC
            """,
            (session["userid"],),
        )
        rows = cursor.fetchall()
    return jsonify([serialize_saved_trip(row) for row in rows])


@app.get("/api/saved-trips/<trip_id>")
def get_saved_trip(trip_id):
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT id, name, plan_data, created_at, updated_at
            FROM saved_trips
            WHERE id = %s AND user_id = %s
            """,
            (trip_id, session["userid"]),
        )
        row = cursor.fetchone()
    if not row:
        return jsonify(error="Saved trip not found."), 404
    return jsonify(serialize_saved_trip(row))


@app.post("/api/saved-trips")
def create_saved_trip():
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    body = json_body()
    payload_error = saved_trip_payload_error(body)
    if payload_error:
        return jsonify(error=payload_error), 400

    plan = body["plan"]
    trip_id = str(uuid.uuid4())
    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO saved_trips (id, user_id, client_key, name, plan_data)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE updated_at = updated_at
            """,
            (
                trip_id,
                session["userid"],
                plan["planId"],
                body["name"].strip(),
                json.dumps(plan, separators=(",", ":"), ensure_ascii=False, allow_nan=False),
            ),
        )
        cursor.execute(
            """
            SELECT id, name, plan_data, created_at, updated_at
            FROM saved_trips
            WHERE user_id = %s AND client_key = %s
            """,
            (session["userid"], plan["planId"]),
        )
        row = cursor.fetchone()
        connection.commit()
    if not row:
        return jsonify(error="The trip could not be saved."), 500
    return jsonify(serialize_saved_trip(row)), 201


@app.put("/api/saved-trips/<trip_id>")
def update_saved_trip(trip_id):
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    body = json_body()
    payload_error = saved_trip_payload_error(body)
    if payload_error:
        return jsonify(error=payload_error), 400

    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            UPDATE saved_trips
            SET name = %s, plan_data = %s, updated_at = CURRENT_TIMESTAMP
            WHERE id = %s AND user_id = %s
            """,
            (
                body["name"].strip(),
                json.dumps(body["plan"], separators=(",", ":"), ensure_ascii=False, allow_nan=False),
                trip_id,
                session["userid"],
            ),
        )
        cursor.execute(
            """
            SELECT id, name, plan_data, created_at, updated_at
            FROM saved_trips
            WHERE id = %s AND user_id = %s
            """,
            (trip_id, session["userid"]),
        )
        row = cursor.fetchone()
        if row:
            connection.commit()
    if not row:
        return jsonify(error="Saved trip not found."), 404
    return jsonify(serialize_saved_trip(row))


@app.post("/api/saved-trips/<trip_id>/duplicate")
def duplicate_saved_trip(trip_id):
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            SELECT id, name, plan_data, created_at, updated_at
            FROM saved_trips
            WHERE id = %s AND user_id = %s
            """,
            (trip_id, session["userid"]),
        )
        original = cursor.fetchone()
        if not original:
            return jsonify(error="Saved trip not found."), 404
        original_trip = serialize_saved_trip(original)
        plan = original_trip["plan"]
        plan["planId"] = str(uuid.uuid4())
        plan["createdAt"] = datetime.now(timezone.utc).isoformat()
        plan["routeEstimate"] = {
            "status": "not_requested",
            "provider": "Google Routes",
            "retrievedAt": None,
            "distanceMeters": None,
            "duration": None,
            "encodedPolyline": None,
            "legs": [],
        }
        for leg in plan["legs"]:
            leg.update({
                "roadDistanceKm": None,
                "roadDuration": None,
                "roadDistanceMeters": None,
                "roadEstimateSource": None,
                "roadEstimateRetrievedAt": None,
            })
        plan["warnings"].append("The saved road estimate was cleared when this journey was duplicated.")
        new_trip_id = str(uuid.uuid4())
        new_name = (original_trip["name"] + " (copy)")[:180]
        cursor.execute(
            """
            INSERT INTO saved_trips (id, user_id, client_key, name, plan_data)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                new_trip_id,
                session["userid"],
                plan["planId"],
                new_name,
                json.dumps(plan, separators=(",", ":"), ensure_ascii=False, allow_nan=False),
            ),
        )
        cursor.execute(
            """
            SELECT id, name, plan_data, created_at, updated_at
            FROM saved_trips
            WHERE id = %s AND user_id = %s
            """,
            (new_trip_id, session["userid"]),
        )
        row = cursor.fetchone()
        connection.commit()
    return jsonify(serialize_saved_trip(row)), 201


@app.delete("/api/saved-trips/<trip_id>")
def delete_saved_trip(trip_id):
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    with db_cursor() as (connection, cursor):
        cursor.execute(
            "DELETE FROM saved_trips WHERE id = %s AND user_id = %s",
            (trip_id, session["userid"]),
        )
        deleted = cursor.rowcount > 0
        if deleted:
            connection.commit()
    if not deleted:
        return jsonify(error="Saved trip not found."), 404
    return jsonify(status="success")


@app.get("/api/bucket-list")
def list_bucket_list():
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT destination_id, created_at
            FROM user_bucket_list
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (session["userid"],),
        )
        rows = cursor.fetchall()
    destinations_by_id = {item["id"]: item for item in DESTINATIONS}
    result = []
    for row in rows:
        destination = destinations_by_id.get(row["destination_id"])
        if destination:
            result.append({
                **destination,
                "destinationId": destination["id"],
                "createdAt": row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"]),
            })
    return jsonify(result)


@app.post("/api/bucket-list")
def add_bucket_list_item():
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    destination_id = json_body().get("destinationId")
    if not isinstance(destination_id, str) or not any(item["id"] == destination_id for item in DESTINATIONS):
        return jsonify(error="Select a destination from the catalogue."), 400
    with db_cursor() as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO user_bucket_list (user_id, destination_id)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE destination_id = VALUES(destination_id)
            """,
            (session["userid"], destination_id),
        )
        connection.commit()
    return jsonify(status="success", destinationId=destination_id), 201


@app.delete("/api/bucket-list/<destination_id>")
def remove_bucket_list_item(destination_id):
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    with db_cursor() as (connection, cursor):
        cursor.execute(
            "DELETE FROM user_bucket_list WHERE user_id = %s AND destination_id = %s",
            (session["userid"], destination_id),
        )
        removed = cursor.rowcount > 0
        if removed:
            connection.commit()
    if not removed and not any(item["id"] == destination_id for item in DESTINATIONS):
        return jsonify(error="Destination not found."), 404
    return jsonify(status="success", removed=removed, destinationId=destination_id)


EXPENSE_CATEGORIES = {"transport", "lodging", "meals", "entry_fees", "donations", "other"}


def parse_expense_payload(body):
    if not isinstance(body, dict):
        return None, "An expense object is required."
    category = body.get("category")
    if not isinstance(category, str) or category not in EXPENSE_CATEGORIES:
        return None, "Select a valid expense category."
    try:
        amount = Decimal(str(body.get("amount", "")))
    except (InvalidOperation, TypeError, ValueError):
        return None, "Amount must be a positive number with up to two decimal places."
    if not amount.is_finite() or amount <= 0 or amount > Decimal("9999999999.99"):
        return None, "Amount must be greater than zero and within the supported range."
    if amount.as_tuple().exponent < -2:
        return None, "Amount must have no more than two decimal places."
    currency = body.get("currency", "INR")
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Za-z]{3}", currency.strip()):
        return None, "Currency must be a three-letter code."
    spent_on_text = body.get("spentOn")
    if not isinstance(spent_on_text, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", spent_on_text):
        return None, "Expense date must use YYYY-MM-DD."
    try:
        spent_on = datetime.strptime(spent_on_text, "%Y-%m-%d").date()
    except ValueError:
        return None, "Expense date must be a valid calendar date."
    note = body.get("note", "")
    if not isinstance(note, str) or len(note) > 500:
        return None, "Note must be 500 characters or fewer."
    return {
        "category": category,
        "amount": amount,
        "currency": currency.strip().upper(),
        "spentOn": spent_on,
        "note": note.strip() or None,
    }, None


def serialize_expense(row):
    amount = row["amount"]
    return {
        "id": str(row["id"]),
        "tripId": str(row["trip_id"]),
        "category": row["category"],
        "amount": f"{Decimal(str(amount)):.2f}",
        "currency": row["currency"],
        "spentOn": row["spent_on"].isoformat() if hasattr(row["spent_on"], "isoformat") else str(row["spent_on"]),
        "note": row["note"],
        "createdAt": row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"]),
        "updatedAt": row["updated_at"].isoformat() if hasattr(row["updated_at"], "isoformat") else str(row["updated_at"]),
    }


@app.get("/api/saved-trips/<trip_id>/expenses")
def list_trip_expenses(trip_id):
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            "SELECT id FROM saved_trips WHERE id = %s AND user_id = %s",
            (trip_id, session["userid"]),
        )
        if not cursor.fetchone():
            return jsonify(error="Saved trip not found."), 404
        cursor.execute(
            """
            SELECT e.id, e.trip_id, e.category, e.amount, e.currency,
                   e.spent_on, e.note, e.created_at, e.updated_at
            FROM trip_expenses e
            INNER JOIN saved_trips s ON s.id = e.trip_id AND s.user_id = e.user_id
            WHERE e.trip_id = %s AND e.user_id = %s
            ORDER BY e.spent_on DESC, e.created_at DESC
            """,
            (trip_id, session["userid"]),
        )
        rows = cursor.fetchall()
    return jsonify([serialize_expense(row) for row in rows])


@app.post("/api/saved-trips/<trip_id>/expenses")
def create_trip_expense(trip_id):
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    body, payload_error = parse_expense_payload(json_body())
    if payload_error:
        return jsonify(error=payload_error), 400
    expense_id = str(uuid.uuid4())
    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            "SELECT id FROM saved_trips WHERE id = %s AND user_id = %s",
            (trip_id, session["userid"]),
        )
        if not cursor.fetchone():
            return jsonify(error="Saved trip not found."), 404
        cursor.execute(
            """
            INSERT INTO trip_expenses
                (id, trip_id, user_id, category, amount, currency, spent_on, note)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                expense_id, trip_id, session["userid"], body["category"],
                body["amount"], body["currency"], body["spentOn"], body["note"],
            ),
        )
        cursor.execute(
            """
            SELECT id, trip_id, category, amount, currency, spent_on, note, created_at, updated_at
            FROM trip_expenses
            WHERE id = %s AND trip_id = %s AND user_id = %s
            """,
            (expense_id, trip_id, session["userid"]),
        )
        row = cursor.fetchone()
        connection.commit()
    if not row:
        return jsonify(error="The expense could not be saved."), 500
    return jsonify(serialize_expense(row)), 201


@app.put("/api/saved-trips/<trip_id>/expenses/<expense_id>")
def update_trip_expense(trip_id, expense_id):
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    body, payload_error = parse_expense_payload(json_body())
    if payload_error:
        return jsonify(error=payload_error), 400
    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            UPDATE trip_expenses
            SET category = %s, amount = %s, currency = %s, spent_on = %s,
                note = %s, updated_at = CURRENT_TIMESTAMP
            WHERE id = %s AND trip_id = %s AND user_id = %s
            """,
            (
                body["category"], body["amount"], body["currency"], body["spentOn"],
                body["note"], expense_id, trip_id, session["userid"],
            ),
        )
        cursor.execute(
            """
            SELECT id, trip_id, category, amount, currency, spent_on, note, created_at, updated_at
            FROM trip_expenses
            WHERE id = %s AND trip_id = %s AND user_id = %s
            """,
            (expense_id, trip_id, session["userid"]),
        )
        row = cursor.fetchone()
        if row:
            connection.commit()
    if not row:
        return jsonify(error="Expense not found."), 404
    return jsonify(serialize_expense(row))


@app.delete("/api/saved-trips/<trip_id>/expenses/<expense_id>")
def delete_trip_expense(trip_id, expense_id):
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    with db_cursor() as (connection, cursor):
        cursor.execute(
            "DELETE FROM trip_expenses WHERE id = %s AND trip_id = %s AND user_id = %s",
            (expense_id, trip_id, session["userid"]),
        )
        deleted = cursor.rowcount > 0
        if deleted:
            connection.commit()
    if not deleted:
        return jsonify(error="Expense not found."), 404
    return jsonify(status="success")


class OtpRateLimitExceeded(Exception):
    def __init__(self, retry_after):
        self.retry_after = max(1, int(retry_after))
        super().__init__("Verification code request limit reached.")


def _otp_rate_bucket_key(kind, subject):
    secret = app.secret_key
    if isinstance(secret, str):
        secret = secret.encode("utf-8")
    value = f"otp-rate:{kind}:{subject}".encode("utf-8")
    return hmac.new(secret, value, hashlib.sha256).hexdigest()


def consume_otp_rate_limit(email, purpose, remote_addr=None, now=None):
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    if now.tzinfo is not None:
        now = now.astimezone(timezone.utc).replace(tzinfo=None)
    if remote_addr is None:
        remote_addr = request.remote_addr

    buckets = [{
        "key": _otp_rate_bucket_key("email", f"{email.strip().lower()}:{purpose}"),
        "limit": OTP_EMAIL_RATE_LIMIT,
        "cooldown": OTP_EMAIL_COOLDOWN_SECONDS,
    }]
    if remote_addr:
        buckets.append({
            "key": _otp_rate_bucket_key("ip", str(remote_addr)),
            "limit": OTP_IP_RATE_LIMIT,
            "cooldown": 0,
        })
    buckets.sort(key=lambda bucket: bucket["key"])

    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            DELETE FROM otp_rate_limits
            WHERE last_requested_at < %s
            ORDER BY last_requested_at
            LIMIT 100
            """,
            (now - timedelta(seconds=OTP_RATE_LIMIT_RETENTION_SECONDS),),
        )
        states = []
        for bucket in buckets:
            cursor.execute(
                """
                INSERT IGNORE INTO otp_rate_limits
                    (bucket_key, window_started_at, request_count, last_requested_at)
                VALUES (%s, %s, 0, NULL)
                """,
                (bucket["key"], now),
            )
            cursor.execute(
                """
                SELECT window_started_at, request_count, last_requested_at
                FROM otp_rate_limits
                WHERE bucket_key = %s
                FOR UPDATE
                """,
                (bucket["key"],),
            )
            record = cursor.fetchone()
            if not record:
                connection.rollback()
                raise RuntimeError("OTP rate-limit state could not be loaded.")

            window_started_at = record["window_started_at"]
            last_requested_at = record["last_requested_at"]
            if window_started_at.tzinfo is not None:
                window_started_at = window_started_at.astimezone(timezone.utc).replace(tzinfo=None)
            if last_requested_at and last_requested_at.tzinfo is not None:
                last_requested_at = last_requested_at.astimezone(timezone.utc).replace(tzinfo=None)
            request_count = int(record["request_count"])
            elapsed = (now - window_started_at).total_seconds()
            if elapsed >= OTP_RATE_WINDOW_SECONDS:
                window_started_at = now
                request_count = 0
                last_requested_at = None
                elapsed = 0

            cooldown_remaining = 0
            if bucket["cooldown"] and last_requested_at:
                cooldown_remaining = bucket["cooldown"] - (now - last_requested_at).total_seconds()
            window_remaining = OTP_RATE_WINDOW_SECONDS - elapsed
            if cooldown_remaining > 0 or request_count >= bucket["limit"]:
                retry_after = max(
                    cooldown_remaining if cooldown_remaining > 0 else 0,
                    window_remaining if request_count >= bucket["limit"] else 0,
                )
                connection.rollback()
                raise OtpRateLimitExceeded(math.ceil(retry_after))
            states.append((bucket["key"], window_started_at, request_count + 1))

        for bucket_key, window_started_at, request_count in states:
            cursor.execute(
                """
                UPDATE otp_rate_limits
                SET window_started_at = %s, request_count = %s, last_requested_at = %s
                WHERE bucket_key = %s
                """,
                (window_started_at, request_count, now, bucket_key),
            )
        connection.commit()


def otp_rate_limit_response(error):
    return (
        jsonify(
            status="failed",
            message=f"Too many verification code requests. Try again in {error.retry_after} seconds.",
        ),
        429,
        {"Retry-After": str(error.retry_after)},
    )


def pending_verification():
    pending = session.get("pending_verification")
    if not isinstance(pending, dict):
        return None
    challenge_token = pending.get("challengeToken")
    purpose = pending.get("purpose")
    if (
        not isinstance(challenge_token, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]{43}", challenge_token)
        or purpose not in ("registration", "login")
    ):
        return None
    return {"challengeToken": challenge_token, "purpose": purpose}


def begin_pending_verification(challenge_token, purpose):
    session.clear()
    session["pending_verification"] = {"challengeToken": challenge_token, "purpose": purpose}


def hash_otp_code(code):
    secret = app.secret_key
    if isinstance(secret, str):
        secret = secret.encode("utf-8")
    return hmac.new(secret, code.encode("utf-8"), hashlib.sha256).hexdigest()


def hash_otp_challenge(challenge_token):
    return hashlib.sha256(challenge_token.encode("utf-8")).hexdigest()


def create_or_replace_otp(email, purpose, challenge_token=None):
    consume_otp_rate_limit(email, purpose)
    is_resend = challenge_token is not None
    challenge_token = challenge_token or secrets.token_urlsafe(32)
    challenge_hash = hash_otp_challenge(challenge_token)
    code = genotp().upper()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    expires_at = now + timedelta(seconds=OTP_TTL_SECONDS)
    with db_cursor() as (connection, cursor):
        cursor.execute(
            """
            DELETE FROM otp_verifications
            WHERE expires_at < %s
            ORDER BY expires_at
            LIMIT 100
            """,
            (now - timedelta(seconds=OTP_RATE_LIMIT_RETENTION_SECONDS),),
        )
        cursor.execute(
            """
            INSERT INTO otp_verifications
                (email, purpose, code_hash, challenge_hash, expires_at, attempts)
            VALUES (%s, %s, %s, %s, %s, 0)
            ON DUPLICATE KEY UPDATE
                code_hash = VALUES(code_hash),
                challenge_hash = VALUES(challenge_hash),
                expires_at = VALUES(expires_at),
                attempts = 0
            """,
            (email, purpose, hash_otp_code(code), challenge_hash, expires_at),
        )
        connection.commit()

    try:
        send_otp(email, code)
    except EmailDeliveryError:
        with db_cursor() as (connection, cursor):
            if is_resend:
                cursor.execute(
                    """
                    UPDATE otp_verifications
                    SET expires_at = %s, attempts = %s
                    WHERE email = %s AND purpose = %s AND challenge_hash = %s
                    """,
                    (
                        datetime.now(timezone.utc).replace(tzinfo=None),
                        OTP_MAX_ATTEMPTS,
                        email,
                        purpose,
                        challenge_hash,
                    ),
                )
            else:
                cursor.execute(
                    "DELETE FROM otp_verifications WHERE email = %s AND purpose = %s",
                    (email, purpose),
                )
            connection.commit()
        raise
    return challenge_token


@app.post("/register")
@app.post("/api/auth/register")
def register():
    data = json_body()
    name = str(data.get("name", data.get("username", ""))).strip()
    email = str(data.get("email", data.get("useremail", ""))).strip().lower()
    password = str(data.get("password", data.get("userpassword", "")))
    if not name or len(name) > 180:
        return jsonify(status="failed", message="Name must be between 1 and 180 characters."), 400
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email) > 254:
        return jsonify(status="failed", message="Valid email is required."), 400
    password_bytes = password.encode("utf-8")
    if len(password) < 12 or len(password_bytes) > 72:
        return jsonify(status="failed", message="Password must be at least 12 characters and no more than 72 UTF-8 bytes."), 400
    password_hash = bcrypt.generate_password_hash(password).decode("utf-8")
    try:
        with db_cursor(dictionary=True) as (connection, cursor):
            cursor.execute("SELECT id, account_status FROM users WHERE email = %s", (email,))
            existing_user = cursor.fetchone()
            if existing_user and existing_user["account_status"] == "active":
                return jsonify(status="failed", message="An account with this email already exists."), 409
            if existing_user:
                cursor.execute(
                    "UPDATE users SET name = %s, password_hash = %s WHERE id = %s",
                    (name, password_hash, existing_user["id"]),
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO users (id, name, email, password_hash, account_status, role)
                    VALUES (%s, %s, %s, %s, 'inactive', 'user')
                    """,
                    (str(uuid.uuid4()), name, email, password_hash),
                )
            connection.commit()
        challenge_token = create_or_replace_otp(email, "registration")
    except OtpRateLimitExceeded as error:
        return otp_rate_limit_response(error)
    except EmailDeliveryError as error:
        return jsonify(status="failed", message=str(error)), 503
    begin_pending_verification(challenge_token, "registration")
    return jsonify(status="success", message="OTP has been sent.", useremail=email), 200


@app.post("/login")
@app.post("/api/auth/login")
def login():
    data = json_body()
    email = str(data.get("email", data.get("useremail", ""))).strip().lower()
    password = str(data.get("password", data.get("userpassword", "")))
    if not email:
        return jsonify(status="failed", message="Email is required."), 400
    if not password or len(password.encode("utf-8")) > 72:
        return jsonify(status="failed", message="Password is required."), 400
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            "SELECT id, name, email, password_hash, account_status, role FROM users WHERE email = %s",
            (email,),
        )
        user = cursor.fetchone()
    if not user or user["account_status"] != "active" or not bcrypt.check_password_hash(user["password_hash"], password):
        return jsonify(status="failed", message="Email or password is incorrect."), 401
    try:
        challenge_token = create_or_replace_otp(email, "login")
    except OtpRateLimitExceeded as error:
        return otp_rate_limit_response(error)
    except EmailDeliveryError as error:
        return jsonify(status="failed", message=str(error)), 503
    begin_pending_verification(challenge_token, "login")
    return jsonify(status="success", message="OTP has been sent.", useremail=email), 200


@app.get("/otp/pending")
@app.get("/api/auth/otp/pending")
def get_pending_otp():
    pending = pending_verification()
    if not pending:
        return jsonify(status="failed", message="No pending verification was found."), 401
    challenge_hash = hash_otp_challenge(pending["challengeToken"])
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT email FROM otp_verifications
            WHERE challenge_hash = %s AND purpose = %s
            """,
            (challenge_hash, pending["purpose"]),
        )
        record = cursor.fetchone()
    if not record:
        return jsonify(status="failed", message="Verification session expired. Start login or registration again."), 401
    return jsonify(
        status="success",
        useremail=record["email"],
        purpose=pending["purpose"],
    )


@app.post("/otp/resend")
@app.post("/api/auth/otp/resend")
def resend_otp():
    pending = pending_verification()
    if not pending:
        return jsonify(status="failed", message="Start login or registration to request a verification code."), 401
    challenge_hash = hash_otp_challenge(pending["challengeToken"])
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT email FROM otp_verifications
            WHERE challenge_hash = %s AND purpose = %s
            """,
            (challenge_hash, pending["purpose"]),
        )
        record = cursor.fetchone()
    if not record:
        return jsonify(status="failed", message="Verification session expired. Start login or registration again."), 401
    try:
        create_or_replace_otp(
            record["email"],
            pending["purpose"],
            pending["challengeToken"],
        )
    except OtpRateLimitExceeded as error:
        return otp_rate_limit_response(error)
    except EmailDeliveryError as error:
        return jsonify(status="failed", message=str(error)), 503
    return jsonify(status="success", message="A new verification code has been sent."), 200


@app.post("/otpverify")
@app.post("/api/auth/otpverify")
def otpverify():
    data = json_body()
    email = str(data.get("email", data.get("userEmail", data.get("useremail", "")))).strip().lower()
    code = str(data.get("otp", data.get("code", ""))).strip().upper()
    purpose = str(data.get("purpose", "registration")).strip().lower()
    if purpose not in ("registration", "login"):
        return jsonify(status="failed", message="OTP purpose is invalid."), 400
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or not re.fullmatch(r"[A-Z0-9]{6}", code):
        return jsonify(status="failed", message="A valid email and 6-character code are required."), 400
    pending = pending_verification()
    if not pending or pending["purpose"] != purpose:
        return jsonify(status="failed", message="Verification session expired. Start login or registration again."), 403
    challenge_hash = hash_otp_challenge(pending["challengeToken"])

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            SELECT code_hash, expires_at, attempts
            FROM otp_verifications
            WHERE email = %s AND purpose = %s AND challenge_hash = %s
            FOR UPDATE
            """,
            (email, purpose, challenge_hash),
        )
        record = cursor.fetchone()
        if not record:
            return jsonify(status="failed", message="OTP missing or expired."), 400
        if record["expires_at"] <= now:
            connection.commit()
            return jsonify(status="failed", message="OTP expired."), 401
        if record["attempts"] >= OTP_MAX_ATTEMPTS:
            connection.commit()
            return jsonify(status="failed", message="Too many incorrect attempts."), 429

        supplied_hash = hash_otp_code(code)
        if not secrets.compare_digest(supplied_hash, record["code_hash"]):
            cursor.execute(
                "UPDATE otp_verifications SET attempts = attempts + 1 WHERE email = %s AND purpose = %s",
                (email, purpose),
            )
            connection.commit()
            return jsonify(status="failed", message="OTP invalid."), 400

        cursor.execute(
            "SELECT id, name, email, role, account_status FROM users WHERE email = %s FOR UPDATE",
            (email,),
        )
        user = cursor.fetchone()
        if not user or (purpose == "login" and user["account_status"] != "active"):
            cursor.execute(
                "DELETE FROM otp_verifications WHERE email = %s AND purpose = %s",
                (email, purpose),
            )
            connection.commit()
            return jsonify(status="failed", message="Account is unavailable."), 401
        if purpose == "registration":
            cursor.execute(
                "UPDATE users SET account_status = 'active' WHERE id = %s",
                (user["id"],),
            )
            user["account_status"] = "active"
        cursor.execute(
            "DELETE FROM otp_verifications WHERE email = %s AND purpose = %s",
            (email, purpose),
        )
        connection.commit()

    session.clear()
    session.permanent = True
    session["userid"] = user["id"]
    return jsonify(
        status="success",
        message="OTP verification successful",
        user={"userid": user["id"], "useremail": email, "username": user["name"], "role": user["role"]},
    ), 200


@app.get("/session")
@app.get("/api/auth/session")
def auth_session():
    if PUBLIC_DEMO:
        session.clear()
        return jsonify(status="failed", message="No session found."), 401
    user_id = session.get("userid")
    if not user_id:
        return jsonify(status="failed", message="No session found."), 401
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            "SELECT id, name, email, role, account_status FROM users WHERE id = %s",
            (user_id,),
        )
        user = cursor.fetchone()
    if not user or user["account_status"] != "active":
        session.clear()
        return jsonify(status="failed", message="Session is no longer valid."), 401
    return jsonify(
        status="success",
        user={"userid": user["id"], "useremail": user["email"], "username": user["name"], "role": user["role"]},
    )


@app.post("/logout")
@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify(status="success", message="Logout successful.")


def bootstrap_admin():
    email = os.getenv("INITIAL_ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("INITIAL_ADMIN_PASSWORD", "")
    name = os.getenv("INITIAL_ADMIN_NAME", "SacredMiles Administrator").strip()
    if not email or not password or len(password) < 16 or len(password.encode("utf-8")) > 72:
        raise RuntimeError(
            "Set INITIAL_ADMIN_EMAIL and a 16- to 72-byte INITIAL_ADMIN_PASSWORD before bootstrapping."
        )
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise RuntimeError("INITIAL_ADMIN_EMAIL must be a valid email address.")
    if not name or len(name) > 180:
        raise RuntimeError("INITIAL_ADMIN_NAME must be between 1 and 180 characters.")
    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            "SELECT id, role FROM users WHERE email = %s OR role = 'admin' LIMIT 1",
            (email,),
        )
        existing = cursor.fetchone()
        if existing:
            if existing["role"] == "admin":
                return False
            raise RuntimeError("The initial admin email already belongs to a non-admin account.")
        cursor.execute(
            """
            INSERT INTO users (id, name, email, password_hash, account_status, role)
            VALUES (%s, %s, %s, %s, 'active', 'admin')
            """,
            (
                str(uuid.uuid4()),
                name,
                email,
                bcrypt.generate_password_hash(password).decode("utf-8"),
            ),
        )
        connection.commit()
    return True


def admin_required_response():
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            "SELECT role, account_status FROM users WHERE id = %s",
            (session["userid"],),
        )
        user = cursor.fetchone()
    if not user or user["account_status"] != "active":
        session.clear()
        return jsonify(error="Your session is no longer valid. Please log in again."), 401
    if user["role"] != "admin":
        return jsonify(error="Administrator access is required."), 403
    return None


def valid_web_url(value, required=False):
    if not value:
        return not required
    if not isinstance(value, str) or len(value) > 1000:
        return False
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc)


def normalize_offer(row):
    row["price"] = f"{row['price']:.2f}"
    return row


PRICE_REPORT_CATEGORIES = frozenset(("Darshan or entry ticket", "Seva or pooja", "Accommodation", "Food or prasadam", "Parking", "Local transport", "Guide charges", "Other"))


def price_report_values(body):
    destination = body.get("destinationId")
    category = body.get("category")
    if not isinstance(destination, str) or not any(item["id"] == destination for item in DESTINATIONS):
        raise ValueError("Select a destination from the catalogue.")
    if not isinstance(category, str) or category not in PRICE_REPORT_CATEGORIES:
        raise ValueError("Invalid category.")
    try:
        amount = Decimal(str(body.get("amount", "")))
        if not amount.is_finite() or amount <= 0 or amount > Decimal("9999999999.99") or amount != amount.quantize(Decimal("0.01")):
            raise ValueError
        visit_date = datetime.strptime(str(body["visitDate"]), "%Y-%m-%d").date()
        if visit_date > datetime.now(timezone.utc).date():
            raise ValueError
    except (InvalidOperation, ValueError, KeyError):
        raise ValueError("Enter a positive amount and a valid, non-future visit date.") from None
    notes = body.get("notes", "")
    if not isinstance(notes, str) or len(notes) > 500:
        raise ValueError("Notes must be no longer than 500 characters.")
    return destination, category, amount, visit_date, notes.strip()


def serialize_price_report(row):
    return {"id": row["id"], "destinationId": row["destination_id"], "category": row["category"],
            "amount": str(row["amount"]), "currency": row["currency"], "visitDate": str(row["visit_date"]),
            "notes": row["notes"], "status": row["status"]}


@app.get("/api/price-reports")
def list_own_price_reports():
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    destination = request.args.get("destinationId", "")
    if not any(item["id"] == destination for item in DESTINATIONS):
        return jsonify(error="Select a destination from the catalogue."), 400
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute("SELECT id,destination_id,category,amount,currency,visit_date,notes,status FROM destination_price_reports WHERE user_id=%s AND destination_id=%s ORDER BY created_at DESC LIMIT 100", (session["userid"], destination))
        return jsonify([serialize_price_report(row) for row in cursor.fetchall()])


@app.post("/api/price-reports")
def submit_price_report():
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    try:
        values = price_report_values(json_body())
    except ValueError as error:
        return jsonify(error=str(error)), 400
    report_id = str(uuid.uuid4())
    with db_cursor() as (connection, cursor):
        cursor.execute("INSERT INTO destination_price_reports(id,user_id,destination_id,category,amount,visit_date,notes) VALUES(%s,%s,%s,%s,%s,%s,%s)", (report_id, session["userid"], *values))
        connection.commit()
    return jsonify(id=report_id, status="pending"), 201


@app.get("/api/admin/price-reports")
def list_admin_price_reports():
    auth_error = admin_required_response()
    if auth_error:
        return auth_error
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute("SELECT id,destination_id,category,amount,currency,visit_date,notes,status FROM destination_price_reports ORDER BY (status='pending') DESC, created_at DESC LIMIT 200")
        return jsonify([serialize_price_report(row) for row in cursor.fetchall()])


@app.patch("/api/admin/price-reports/<report_id>")
def review_price_report(report_id):
    auth_error = admin_required_response()
    if auth_error:
        return auth_error
    status = json_body().get("status")
    if status not in ("reviewed", "rejected", "pending"):
        return jsonify(error="Invalid report review status."), 400
    with db_cursor() as (connection, cursor):
        cursor.execute("UPDATE destination_price_reports SET status=%s WHERE id=%s", (status, report_id))
        connection.commit()
    return jsonify(status=status)


@app.get("/api/offers")
def list_offers():
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT id, service_type, title, description, origin, destination,
                   price, currency, source_url, booking_url, valid_until, updated_at
            FROM service_offers
            WHERE active = TRUE AND (valid_until IS NULL OR valid_until > UTC_TIMESTAMP())
            ORDER BY updated_at DESC
            """
        )
        offers = [normalize_offer(row) for row in cursor.fetchall()]
    return jsonify(offers)


@app.post("/api/admin/offers")
def create_offer():
    auth_error = admin_required_response()
    if auth_error:
        return auth_error

    body = json_body()
    service_type = body.get("serviceType")
    title = str(body.get("title", "")).strip()
    description = str(body.get("description", "")).strip()
    origin = str(body.get("origin", "")).strip()
    destination = str(body.get("destination", "")).strip()
    currency = str(body.get("currency", "INR")).upper()
    source_url = body.get("sourceUrl")
    booking_url = body.get("bookingUrl") or None
    if service_type not in ("train", "bus", "hotel"):
        return jsonify(error="serviceType must be train, bus, or hotel."), 400
    if not title or len(title) > 180:
        return jsonify(error="Title must be between 1 and 180 characters."), 400
    if len(description) > 4000 or len(origin) > 180 or len(destination) > 180:
        return jsonify(error="Offer details exceed the allowed length."), 400
    if not re.fullmatch(r"[A-Z]{3}", currency):
        return jsonify(error="Currency must be a three-letter code."), 400
    if not valid_web_url(source_url, required=True) or not valid_web_url(booking_url):
        return jsonify(error="Source and booking links must be valid HTTPS URLs."), 400
    try:
        price = Decimal(str(body.get("price", "")))
    except InvalidOperation:
        return jsonify(error="Price must be a positive number."), 400
    if not price.is_finite() or price <= 0 or price > Decimal("9999999999.99"):
        return jsonify(error="Price must be greater than zero and within the supported range."), 400

    if not body.get("validUntil"):
        return jsonify(error="A price validity end time is required."), 400
    try:
        valid_until = datetime.fromisoformat(str(body["validUntil"]).replace("Z", "+00:00"))
        if valid_until.tzinfo:
            valid_until = valid_until.astimezone(timezone.utc).replace(tzinfo=None)
    except ValueError:
        return jsonify(error="validUntil must be a valid ISO date/time."), 400
    if valid_until <= datetime.now(timezone.utc).replace(tzinfo=None):
        return jsonify(error="validUntil must be in the future."), 400

    offer_id = str(uuid.uuid4())
    with db_cursor() as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO service_offers
                (id, service_type, title, description, origin, destination, price,
                 currency, source_url, booking_url, valid_until, created_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                offer_id, service_type, title, description, origin, destination,
                price, currency, source_url, booking_url, valid_until, session["userid"],
            ),
        )
        connection.commit()
    return jsonify(status="success", id=offer_id), 201


@app.delete("/api/admin/offers/<offer_id>")
def deactivate_offer(offer_id):
    auth_error = admin_required_response()
    if auth_error:
        return auth_error
    with db_cursor() as (connection, cursor):
        cursor.execute(
            "UPDATE service_offers SET active = FALSE WHERE id = %s",
            (offer_id,),
        )
        if cursor.rowcount == 0:
            return jsonify(error="Offer not found."), 404
        connection.commit()
    return jsonify(status="success")


@app.post("/api/curator-requests")
def create_curator_request():
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    body = json_body()
    trip = body.get("trip")
    if not isinstance(trip, dict):
        return jsonify(error="A planned trip is required."), 400
    try:
        days = int(trip.get("days", 0))
    except (TypeError, ValueError):
        return jsonify(error="Trip duration must be an integer."), 400
    itinerary = trip.get("itinerary")
    trip_name = str(trip.get("name", "")).strip()
    if not 3 <= days <= 48 or not isinstance(itinerary, list) or not itinerary or len(itinerary) > 48:
        return jsonify(error="Trip duration or itinerary is invalid."), 400
    if not trip_name or len(trip_name) > 180:
        return jsonify(error="Trip name must be between 1 and 180 characters."), 400

    contact_phone = str(body.get("contactPhone", "")).strip()
    message = str(body.get("message", "")).strip()
    if contact_phone and not re.fullmatch(r"[0-9+() -]{5,30}", contact_phone):
        return jsonify(error="Enter a valid contact phone number."), 400
    if len(message) > 2000:
        return jsonify(error="Message must be 2000 characters or fewer."), 400
    trip_json = json.dumps(trip, separators=(",", ":"), ensure_ascii=False)
    request_id = str(uuid.uuid4())
    with db_cursor() as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO curator_requests
                (id, user_id, trip_name, trip_data, contact_phone, message)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (request_id, session["userid"], trip_name, trip_json, contact_phone or None, message or None),
        )
        connection.commit()
    return jsonify(status="success", requestId=request_id), 201


@app.get("/api/curator-requests")
def list_user_curator_requests():
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT id, trip_name, status, admin_notes, created_at, updated_at
            FROM curator_requests WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (session["userid"],),
        )
        rows = cursor.fetchall()
    return jsonify(rows)


@app.get("/api/admin/curator-requests")
def list_admin_curator_requests():
    auth_error = admin_required_response()
    if auth_error:
        return auth_error
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT r.id, r.trip_name, r.trip_data, r.contact_phone, r.message,
                   r.status, r.admin_notes, r.created_at, r.updated_at,
                   u.name AS user_name, u.email AS user_email
            FROM curator_requests AS r
            JOIN users AS u ON u.id = r.user_id
            ORDER BY r.created_at DESC
            """
        )
        rows = cursor.fetchall()
    for row in rows:
        if isinstance(row["trip_data"], str):
            row["trip_data"] = json.loads(row["trip_data"])
    return jsonify(rows)


@app.patch("/api/admin/curator-requests/<request_id>")
def update_curator_request(request_id):
    auth_error = admin_required_response()
    if auth_error:
        return auth_error
    body = json_body()
    status = body.get("status")
    admin_notes = str(body.get("adminNotes", "")).strip()
    if status not in ("pending", "contacted", "closed"):
        return jsonify(error="Status must be pending, contacted, or closed."), 400
    if len(admin_notes) > 4000:
        return jsonify(error="Admin notes must be 4000 characters or fewer."), 400
    with db_cursor() as (connection, cursor):
        cursor.execute("SELECT id FROM curator_requests WHERE id = %s", (request_id,))
        if not cursor.fetchone():
            return jsonify(error="Trip request not found."), 404
        cursor.execute(
            "UPDATE curator_requests SET status = %s, admin_notes = %s WHERE id = %s",
            (status, admin_notes or None, request_id),
        )
        connection.commit()
    return jsonify(status="success")


@app.post("/api/travel-data")
def travel_data():
    auth_error = login_required_response()
    if auth_error:
        return auth_error
    body = json_body()
    origin, origin_error = validate_origin(body.get("origin"))
    if origin is None:
        return jsonify(error=origin_error or "Select a valid starting place."), 400
    destinations_input = body.get("destinations")
    if not isinstance(destinations_input, list) or not 1 <= len(destinations_input) <= 48:
        return jsonify(error="destinations must contain between 1 and 48 itinerary destinations."), 400
    coordinates = []
    for destination in destinations_input:
        if not isinstance(destination, dict):
            return jsonify(error="Each itinerary destination must include coordinates."), 400
        point = destination.get("coordinates")
        if not isinstance(point, list) or len(point) != 2:
            return jsonify(error="Each itinerary destination must include valid coordinates."), 400
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in point):
            return jsonify(error="Each itinerary destination must include valid coordinates."), 400
        latitude, longitude = point
        if (
            not math.isfinite(latitude)
            or not math.isfinite(longitude)
            or not 6 <= latitude <= 38
            or not 68 <= longitude <= 98
        ):
            return jsonify(error="Each itinerary destination must be within India."), 400
        coordinates.append([float(latitude), float(longitude)])

    retrieved_at = datetime.now(timezone.utc).isoformat()
    route_estimate = {
        "status": "unavailable",
        "provider": "Google Routes",
        "retrievedAt": retrieved_at,
        "distanceMeters": None,
        "duration": None,
        "encodedPolyline": None,
        "legs": [],
    }
    warnings = []
    api_key = os.getenv("GOOGLE_MAPS_SERVER_KEY")
    if not api_key:
        warnings.append("Google Routes is not configured; road distances and travel times are unavailable.")
    else:
        try:
            def waypoint(coordinates):
                return {"location": {"latLng": {"latitude": float(coordinates[0]), "longitude": float(coordinates[1])}}}
            route_response = requests.post(
                "https://routes.googleapis.com/directions/v2:computeRoutes",
                headers={"Content-Type": "application/json", "X-Goog-Api-Key": api_key, "X-Goog-FieldMask": "routes.distanceMeters,routes.duration,routes.polyline.encodedPolyline,routes.legs"},
                json={"origin": waypoint(origin["coordinates"]), "destination": waypoint(coordinates[-1]), "intermediates": [waypoint(item) for item in coordinates[:-1]], "travelMode": "DRIVE", "routingPreference": "TRAFFIC_AWARE", "units": "METRIC"},
                timeout=10,
            )
            route_response.raise_for_status()
            provider_payload = route_response.json()
            if not isinstance(provider_payload, dict):
                raise ValueError("Google Routes returned an invalid response.")
            routes = provider_payload.get("routes")
            route = routes[0] if isinstance(routes, list) and routes else None
            if not isinstance(route, dict):
                route_estimate["status"] = "error"
                warnings.append("Google Routes returned no route for these stops.")
            else:
                distance_meters = route.get("distanceMeters")
                duration = route.get("duration")
                if (
                    isinstance(distance_meters, bool)
                    or not isinstance(distance_meters, (int, float))
                    or not math.isfinite(distance_meters)
                    or distance_meters < 0
                    or not isinstance(duration, str)
                ):
                    raise ValueError("Google Routes returned invalid distance or duration data.")
                provider_legs = route.get("legs", [])
                if not isinstance(provider_legs, list):
                    provider_legs = []
                polyline = route.get("polyline")
                if not isinstance(polyline, dict):
                    polyline = {}
                route_estimate.update({
                    "status": "available" if len(provider_legs) == len(coordinates) else "partial",
                    "distanceMeters": distance_meters,
                    "duration": duration,
                    "encodedPolyline": polyline.get("encodedPolyline"),
                    "legs": [
                        {
                            "sequence": index + 1,
                            "distanceMeters": leg.get("distanceMeters") if isinstance(leg.get("distanceMeters"), (int, float)) and not isinstance(leg.get("distanceMeters"), bool) else None,
                            "duration": leg.get("duration") if isinstance(leg.get("duration"), str) else None,
                        }
                        for index, leg in enumerate(provider_legs)
                        if isinstance(leg, dict)
                    ],
                })
                if route_estimate["status"] == "partial":
                    warnings.append("Google Routes returned only part of the requested leg data.")
        except (requests.RequestException, ValueError):
            route_estimate["status"] = "error"
            warnings.append("Google Routes could not be reached or returned invalid data.")
    return jsonify(
        routeEstimate=route_estimate,
        warnings=warnings,
        attribution="Google Maps Platform",
    )


@app.post("/api/temple-story")
def temple_story():
    auth_error = login_required_response()
    if auth_error:
        return auth_error

    body = json_body()
    destination_id = body.get("destinationId")
    destination = next(
        (item for item in DESTINATIONS if item["id"] == destination_id and item["storyEligible"]),
        None,
    )
    if not destination:
        return jsonify(error="A destination eligible for temple storytelling is required."), 400

    api_key = os.getenv("RADOX_API_KEY")
    if not api_key:
        return jsonify(error="Temple story generation is not configured on the server."), 503

    model = os.getenv("RADOX_MODEL", "gemini-3.7-flash")
    try:
        provider_response = requests.post(
            "https://radoxai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Write a respectful, engaging cultural story inspired only by the supplied "
                            "temple name, state, and description. Do not invent dates, historical events, "
                            "architecture, rituals, opening hours, fees, or visitor instructions. Identify "
                            "legend or belief as tradition, not verified fact. Keep it under 500 words."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Temple: {destination['name']}\nState: {destination['state']}\n"
                            f"Available description: {destination['description']}"
                        ),
                    },
                ],
                "max_tokens": 700,
            },
            timeout=20,
        )
        provider_response.raise_for_status()
        provider_data = provider_response.json()
    except requests.RequestException:
        app.logger.exception("Temple story provider request failed.")
        return jsonify(error="Temple story generation is temporarily unavailable."), 502

    choices = provider_data.get("choices") if isinstance(provider_data, dict) else None
    first_choice = choices[0] if isinstance(choices, list) and choices else None
    message = first_choice.get("message") if isinstance(first_choice, dict) else None
    story = message.get("content") if isinstance(message, dict) else None
    if not isinstance(story, str) or not story.strip():
        app.logger.error("Temple story provider returned an empty or malformed response.")
        return jsonify(error="Temple story generation returned an invalid response."), 502

    return jsonify(
        story=story.strip()[:5000],
        disclaimer="AI-generated cultural storytelling, not a verified temple guide. Confirm facts and visitor information with official sources.",
        model=model,
    )


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def spa(path):
    if path == "api" or path.startswith("api/"):
        return jsonify(error="API route not found."), 404
    dist = DIST / "dist"
    if path and (dist / path).is_file():
        return send_from_directory(dist, path)
    index = dist / "index.html"
    if index.is_file():
        return send_from_directory(dist, "index.html")
    return jsonify(error="React build not found. Run npm run build."), 404


if __name__ == "__main__":
    if sys.argv[1:] == ["--bootstrap-admin"]:
        with app.app_context():
            created = bootstrap_admin()
        print("Initial administrator created." if created else "An administrator already exists; no changes made.")
    else:
        app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
