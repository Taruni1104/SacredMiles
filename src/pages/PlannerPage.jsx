import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Calendar, MapPin, Sparkles, Settings } from "lucide-react";
import { rememberActivePlan } from "../legacy/journey.js";
import ItineraryTimeline from "../components/ItineraryTimeline.jsx";
import { fetchSavedTrip, saveTrip, useSession } from "../storage.jsx";
import api, { apiError } from "../api.js";

function formatDriveDuration(value) {
  const seconds = Number.parseFloat(String(value).replace(/s$/, ""));
  if (!Number.isFinite(seconds)) return "unavailable";
  const minutes = Math.round(seconds / 60);
  const hours = Math.floor(minutes / 60);
  return hours ? `${hours} hr ${minutes % 60} min` : `${minutes} min`;
}

function attachRouteEstimate(plan, routeEstimate, warnings = []) {
  const providerLegs = routeEstimate.legs || [];
  const legs = plan.legs.map((leg) => {
    const providerLeg = providerLegs.find((candidate) => candidate.sequence === leg.sequence);
    return providerLeg
      ? {
          ...leg,
          roadDistanceMeters: providerLeg.distanceMeters,
          roadDuration: providerLeg.duration,
          roadEstimateSource: routeEstimate.provider,
          roadEstimateRetrievedAt: routeEstimate.retrievedAt
        }
      : leg;
  });
  return {
    ...plan,
    legs,
    routeEstimate,
    warnings: [...plan.warnings, ...warnings]
  };
}

export default function PlannerPage({ destinations }) {
  const session = useSession();
  const [searchParams] = useSearchParams();
  const [days, setDays] = useState(3);
  const [startDate, setStartDate] = useState("");
  const [manualCoordinates, setManualCoordinates] = useState(false);
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [selectedState, setSelectedState] = useState("All India");
  const [tripType, setTripType] = useState(searchParams.get("type") || "balanced");
  const [plan, setPlan] = useState(null);
  const [previewOnly, setPreviewOnly] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [notice, setNotice] = useState("");
  const [noticeType, setNoticeType] = useState("info");
  const [originQuery, setOriginQuery] = useState("");
  const [originOptions, setOriginOptions] = useState([]);
  const [selectedOrigin, setSelectedOrigin] = useState(null);
  const [originMessage, setOriginMessage] = useState("");
  const [originMessageType, setOriginMessageType] = useState("info");
  const [isSearchingOrigin, setIsSearchingOrigin] = useState(false);
  const [requiredDestinationIds, setRequiredDestinationIds] = useState([]);
  const [destinationSearch, setDestinationSearch] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [curatorNote, setCuratorNote] = useState("");
  const [isSubmittingRequest, setIsSubmittingRequest] = useState(false);
  const [requestMessage, setRequestMessage] = useState("");
  const [editingTripId, setEditingTripId] = useState("");
  const [tripName, setTripName] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [isLoadingSavedTrip, setIsLoadingSavedTrip] = useState(false);
  const states = ["All India", ...new Set(destinations.map((destination) => destination.state))];
  const availableDestinations = destinations.filter((destination) => (
    (selectedState === "All India" || destination.state === selectedState)
    && `${destination.name} ${destination.state}`.toLowerCase().includes(destinationSearch.toLowerCase())
  ));
  const selectedDestinations = destinations.filter((destination) => requiredDestinationIds.includes(destination.id));
  const hasRegionMismatch = selectedDestinations.some(
    (destination) => selectedState !== "All India" && destination.state !== selectedState
  );
  const requestedDays = days;
  const hasTooManyRequiredStops = requiredDestinationIds.length > requestedDays;

  useEffect(() => {
    const destinationId = searchParams.get("destination");
    const destination = destinations.find((item) => item.id === destinationId);
    if (!destination) return;
    setSelectedState("All India");
    setRequiredDestinationIds((current) => (
      current.includes(destination.id) ? current : [...current, destination.id]
    ));
    setPlan(null);
  }, [destinations, searchParams]);

  useEffect(() => {
    const tripId = searchParams.get("tripId");
    if (!tripId) {
      setEditingTripId("");
      setTripName("");
      setPlan(null);
      setPreviewOnly(false);
      setSelectedOrigin(null);
      setOriginQuery("");
      setOriginOptions([]);
      setIsLoadingSavedTrip(false);
      if (!searchParams.get("destination")) setRequiredDestinationIds([]);
      return undefined;
    }
    let active = true;
    setIsLoadingSavedTrip(true);
    setNotice("");
    setPlan(null);
    setEditingTripId("");
    setSelectedOrigin(null);
    fetchSavedTrip(tripId)
      .then((savedTrip) => {
        if (!active) return;
        const savedPlan = savedTrip.plan;
        setEditingTripId(savedTrip.id);
        setTripName(savedTrip.name);
        setPlan(savedPlan);
        setPreviewOnly(false);
        setDays(savedPlan.duration.requestedDays);
        setStartDate(savedPlan.travelDates?.startDate || "");
        setSelectedState(savedPlan.scope.state);
        setTripType(savedPlan.scope.tripType);
        setRequiredDestinationIds(savedPlan.scope.requiredDestinationIds);
        setSelectedOrigin(savedPlan.origin);
        setOriginQuery(savedPlan.origin.name);
        setOriginMessage("Saved journey loaded. Change its inputs and regenerate to update it.");
        setOriginMessageType("info");
      })
      .catch((error) => {
        if (active) {
          setNotice(error.message);
          setNoticeType("danger");
        }
      })
      .finally(() => {
        if (active) setIsLoadingSavedTrip(false);
      });
    return () => { active = false; };
  }, [searchParams]);

  useEffect(() => { if (plan) rememberActivePlan(plan); }, [plan]);

  async function searchOrigin(event) {
    event?.preventDefault();
    setIsSearchingOrigin(true);
    setOriginMessage("");
    setOriginOptions([]);
    setSelectedOrigin(null);
    setPlan(null);
    try {
      const response = await api.post("/api/geocode-origin", { query: originQuery });
      const result = response.data;
      const results = result.results.map((place) => ({ ...place, retrievedAt: result.retrievedAt }));
      setOriginOptions(results);
      if (results.length === 1) {
        setSelectedOrigin(results[0]);
        setOriginMessage("Starting place selected.");
        setOriginMessageType("success");
        return results[0];
      }
      setOriginMessage(`${results.length} results found. Select the correct starting place, then generate.`);
      setOriginMessageType("success");
      return null;
    } catch (error) {
      setOriginMessage(apiError(error, "Place search is unavailable."));
      setOriginMessageType("danger");
    } finally {
      setIsSearchingOrigin(false);
    }
  }

  async function generate() {
    setIsGenerating(true);
    setNotice("");
    setPlan(null);
    const guestPreview = !session;
    try {
      let origin = selectedOrigin;
      if (!origin && manualCoordinates) {
        const lat = Number(latitude), lng = Number(longitude);
        if (!originQuery.trim() || !latitude.trim() || !longitude.trim() || !Number.isFinite(lat) || !Number.isFinite(lng) || lat < 6 || lat > 38 || lng < 68 || lng > 98) {
          setOriginMessage("Enter a public starting place and valid coordinates within India (latitude 6–38, longitude 68–98).");
          setOriginMessageType("danger");
          return;
        }
        origin = {name:originQuery.trim(),coordinates:[lat,lng],source:"User-provided coordinates"};
        setSelectedOrigin(origin);
      }
      if (!origin) {
        if (originOptions.length > 1) { setOriginMessage("Choose the matching starting place before generating.");setOriginMessageType("danger");return; }
        origin = await searchOrigin();
        if (!origin) return;
      }
      const response = await api.post(guestPreview ? "/api/itinerary-preview" : "/api/itinerary", {
        origin,
        state: selectedState,
        tripType,
        requiredDestinationIds,
        days,
        startDate: startDate || null
      });
      const result = response.data;
      const generatedPlan = guestPreview ? result.plan : result;
      if (!generatedPlan || generatedPlan.schemaVersion !== 1) {
        throw new Error("The Trip Planner returned an unsupported plan format.");
      }
      setPlan(generatedPlan);
      setPreviewOnly(guestPreview);

      if (guestPreview) return;

      try {
        const travelResponse = await api.post("/api/travel-data", {
          origin: generatedPlan.origin,
          destinations: generatedPlan.stops
        });
        const travelData = travelResponse.data;
        setPlan(attachRouteEstimate(generatedPlan, travelData.routeEstimate, travelData.warnings));
      } catch (routeError) {
        const routeEstimate = {
          status: "error",
          provider: "Google Routes",
          retrievedAt: new Date().toISOString(),
          distanceMeters: null,
          duration: null,
          encodedPolyline: null
        };
        setPlan(attachRouteEstimate(
          generatedPlan,
          routeEstimate,
          [`Road estimate request failed: ${apiError(routeError, "Route estimate is unavailable.")}`]
        ));
      }
    } catch (error) {
      setNotice(apiError(error, "Trip plan could not be generated."));
      setNoticeType("danger");
    } finally {
      setIsGenerating(false);
    }
  }

  async function save() {
    if (!plan) return;
    setIsSaving(true);
    setNotice("");
    try {
      const name = tripName.trim() || `${selectedState} ${tripType} journey`;
      const savedTrip = await saveTrip({ name, plan }, editingTripId || null);
      setEditingTripId(savedTrip.id);
      setTripName(savedTrip.name);
      setNotice("Trip saved to your account. You can reopen it from My journeys.");
      setNoticeType("success");
    } catch (error) {
      setNotice(error.message);
      setNoticeType("danger");
    } finally {
      setIsSaving(false);
    }
  }

  async function sendToCurator(event) {
    event.preventDefault();
    setIsSubmittingRequest(true);
    setRequestMessage("");
    try {
      await api.post("/api/curator-requests", {
        trip: {
          name: `${selectedState} ${tripType} journey`,
          days: plan.duration.requestedDays,
          state: selectedState,
          tripType,
          itinerary: plan.days,
          plan
        },
        contactPhone,
        message: curatorNote
      });
      setRequestMessage("Your trip was sent to the curator. The team will contact you using your account email.");
      setCuratorNote("");
    } catch (error) {
      setRequestMessage(apiError(error, "Could not send your trip to the curator."));
    } finally {
      setIsSubmittingRequest(false);
    }
  }

  return (
    <main className="container py-5">
      <div className="row g-4">
        <aside className="col-12 col-lg-4">
          <div className="planner-controls card border-0 shadow-lg p-4 sticky-top">
            <h2 className="h4"><Settings size={20} /> Trip Planner</h2>
            <form className="mt-4" onSubmit={searchOrigin}>
              <label className="form-label" htmlFor="origin-search">Starting place</label>
              <p className="form-text">Search for a town, station, airport, or public landmark in India. Do not enter a private home address; your search is sent to OpenStreetMap Nominatim.</p>
              <div className="input-group">
                <input
                  id="origin-search"
                  className="form-control"
                  type="search"
                  disabled={isSearchingOrigin || isGenerating}
                  maxLength="200"
                  value={originQuery}
                  onChange={(event) => {
                    setOriginQuery(event.target.value);
                    setOriginMessage("");
                    setOriginOptions([]);
                    setSelectedOrigin(null);
                    setPlan(null);
                  }}
                  placeholder="e.g. Chennai Central"
                  required
                />
                <button className="btn btn-outline-forest" type="submit" disabled={isSearchingOrigin || isGenerating || manualCoordinates || originQuery.trim().length < 3}>
                  {isSearchingOrigin ? "Searching..." : "Search"}
                </button>
              </div>
              <div className="form-check mt-3"><input id="manual-origin" className="form-check-input" type="checkbox" checked={manualCoordinates} disabled={isSearchingOrigin || isGenerating} onChange={e=>{setManualCoordinates(e.target.checked);setOriginOptions([]);setSelectedOrigin(null);setOriginMessage("");setPlan(null);}}/><label htmlFor="manual-origin" className="form-check-label">Use coordinates instead if search is unavailable</label></div>
              {manualCoordinates && <div className="row g-2 mt-2"><div className="col"><label htmlFor="origin-lat" className="form-label">Latitude</label><input id="origin-lat" className="form-control" inputMode="decimal" value={latitude} disabled={isGenerating} onChange={e=>{setLatitude(e.target.value);setSelectedOrigin(null);setPlan(null);}} placeholder="13.0827"/></div><div className="col"><label htmlFor="origin-lng" className="form-label">Longitude</label><input id="origin-lng" className="form-control" inputMode="decimal" value={longitude} disabled={isGenerating} onChange={e=>{setLongitude(e.target.value);setSelectedOrigin(null);setPlan(null);}} placeholder="80.2707"/></div><small>Use known public-location coordinates only; they are not independently geocoded.</small></div>}
              {originMessage && <p className={`small mt-2 text-${originMessageType}`} role={originMessageType === "danger" ? "alert" : "status"}>{originMessage}</p>}
              {originOptions.length > 0 && (
                <fieldset className="mt-3">
                  <legend className="form-label">Choose the matching place</legend>
                  {originOptions.map((place, index) => (
                    <div className="form-check" key={`${place.name}-${index}`}>
                      <input
                        className="form-check-input"
                        type="radio"
                        id={`origin-option-${index}`}
                        disabled={isGenerating}
                        name="origin-option"
                        checked={selectedOrigin?.name === place.name && selectedOrigin?.coordinates[0] === place.coordinates[0] && selectedOrigin?.coordinates[1] === place.coordinates[1]}
                        onChange={() => {
                          setSelectedOrigin(place);
                          setPlan(null);
                        }}
                      />
                      <label className="form-check-label" htmlFor={`origin-option-${index}`}>{place.name}</label>
                    </div>
                  ))}
                </fieldset>
              )}
              {selectedOrigin && <p className="small text-success mt-2 mb-0">Starting point: {selectedOrigin.name}</p>}
              <p className="small mt-2 mb-0">
                Search results © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a>.
              </p>
            </form>
            <div className="mt-4">
              <label className="form-label" htmlFor="trip-duration"><Calendar size={16} /> Duration (Days)</label>
              <div className="d-flex align-items-center gap-3">
                <input id="trip-duration" className="form-range" type="range" min="3" max="48" value={days} disabled={isGenerating} onChange={(event) => { setDays(Number(event.target.value)); setPlan(null); }} />
                <strong className="h4 mb-0 text-forest">{days}</strong>
              </div>
              <label htmlFor="start-date" className="form-label mt-3">Trip start date (optional)</label><input type="date" id="start-date" className="form-control" value={startDate} max="2099-12-31" disabled={isGenerating} onChange={e=>{setStartDate(e.target.value);setPlan(null);}}/>
            </div>
            <div className="mt-4">
              <label className="form-label" htmlFor="trip-type">Travel preference</label>
              <select id="trip-type" disabled={isGenerating} className="form-select" value={tripType} onChange={(event) => { setTripType(event.target.value); setPlan(null); }}>
                <option value="balanced">Balanced journey</option>
                <option value="pilgrimage">Pilgrimage focused</option>
                <option value="sightseeing">Sightseeing and culture</option>
              </select>
            </div>
            <div className="mt-4">
              <label className="form-label"><MapPin size={16} /> Preference Region</label>
              <div className="row g-2">
                {states.map((state) => (
                  <div className="col-6" key={state}>
                    <button type="button" disabled={isGenerating} aria-pressed={selectedState === state} className={`btn btn-sm w-100 ${selectedState === state ? "btn-forest" : "btn-outline-secondary"}`} onClick={() => { setSelectedState(state); setPlan(null); }}>{state}</button>
                  </div>
                ))}
              </div>
            </div>
            <details className="mt-4">
              <summary className="form-label">Choose must-visit places (optional)</summary>
              <label className="form-label mt-3" htmlFor="destination-search">Search destinations</label>
              <input
                id="destination-search"
                className="form-control"
                type="search"
                value={destinationSearch}
                onChange={(event) => setDestinationSearch(event.target.value)}
              />
              {selectedDestinations.length > 0 && (
                <div className="mt-3">
                  <p className="small mb-2">Selected must-visits</p>
                  {selectedDestinations.map((destination) => (
                    <button
                      className="btn btn-sm btn-outline-forest me-2 mb-2"
                      type="button"
                      key={destination.id}
                      disabled={isGenerating}
                      onClick={() => {
                        setRequiredDestinationIds((current) => current.filter((id) => id !== destination.id));
                        setPlan(null);
                      }}
                    >
                      Remove {destination.name}
                    </button>
                  ))}
                </div>
              )}
              <div className="mt-2" role="group" aria-label="Available destinations">
                {availableDestinations.map((destination) => (
                  <div className="form-check" key={destination.id}>
                    <input
                      className="form-check-input"
                      type="checkbox"
                      id={`required-${destination.id}`}
                      disabled={isGenerating}
                      checked={requiredDestinationIds.includes(destination.id)}
                      onChange={(event) => {
                        setRequiredDestinationIds((current) => event.target.checked
                          ? [...current, destination.id]
                          : current.filter((id) => id !== destination.id));
                        setPlan(null);
                      }}
                    />
                    <label className="form-check-label" htmlFor={`required-${destination.id}`}>{destination.name} <span className="text-secondary">· {destination.state}</span></label>
                  </div>
                ))}
                {availableDestinations.length === 0 && <p className="small text-secondary mt-2">No destinations match this search.</p>}
              </div>
              {hasRegionMismatch && <p className="small text-danger mt-2" role="alert">Some selected must-visits are outside this region. Remove them or choose All India.</p>}
              {hasTooManyRequiredStops && <p className="small text-danger mt-2" role="alert">The requested duration cannot include every selected must-visit. Increase the duration or remove places.</p>}
            </details>
            {session ? (
              <button type="button" className="btn btn-forest w-100 mt-4" disabled={isGenerating || isSearchingOrigin || originQuery.trim().length < 3 || hasRegionMismatch || hasTooManyRequiredStops} onClick={generate}>
                {isGenerating ? "Building draft..." : <>Generate My Trip Plan <Sparkles size={18} /></>}
              </button>
            ) : (
              <div className="d-grid gap-2 mt-4">
                <button type="button" className="btn btn-forest" disabled={isGenerating || isSearchingOrigin || originQuery.trim().length < 3 || hasRegionMismatch || hasTooManyRequiredStops} onClick={generate}>
                  {isGenerating ? "Building sample..." : "Generate My Trip Plan"}
                </button>
                <Link className="btn btn-outline-forest" to="/register">Create an account to save your trip plan</Link>
                <Link className="btn btn-link" to="/login">Already have an account? Log in</Link>
              </div>
            )}
          </div>
        </aside>
        <section className="col-12 col-lg-8">
          {isLoadingSavedTrip && <p role="status">Loading saved journey…</p>}
          {notice && <div className={`alert alert-${noticeType}`} role={noticeType === "danger" ? "alert" : "status"}>{notice}</div>}
          {plan ? (
            <>
              <h2>{previewOnly ? "My Trip Plan preview" : "My Trip Plan"}</h2>
              {editingTripId && <p className="small text-secondary">Editing an account-saved journey.</p>}
              <p className="text-secondary">
                {plan.duration.plannedDays} of {plan.duration.requestedDays} requested days have assigned stops · {plan.scope.state} · {plan.scope.tripType}
              </p>
              <div className="alert alert-warning" role="note">
                <strong>{previewOnly ? "Illustrative guest preview." : "Draft, not a verified travel plan."}</strong>{" "}
                Starts at {plan.origin.name}. Ends at {plan.stops.at(-1)?.name || "the last assigned stop"}. {plan.travelDates?.startDate ? `${plan.travelDates.startDate} to ${plan.travelDates.endDate}.` : "Dates not selected."} Stop order uses straight-line distance, not road routing. Travel allowances are planning assumptions, not verified times. Visits, fares, and return travel require confirmation.
              </div>
              <div className="card border-0 shadow-sm mb-4">
                <div className="card-body">
                  <h3 className="h5">Journey overview</h3>
                  <p className="mb-1">{plan.legs.reduce((total,leg)=>total+leg.straightLineDistanceKm,0)} km direct distance across {plan.legs.length} legs{plan.legs.every(leg=>Number.isFinite(leg.planningTravelHours)) ? ` · ${Math.round(plan.legs.reduce((total,leg)=>total+leg.planningTravelHours,0)*10)/10} hours illustrative travel allowance` : ""}.</p>
                  <p className="small text-secondary">Not a verified road distance or scheduled travel time. For a budget scenario based on this route, use Review trip budget.</p>
                  <h3 className="h5">Road-route estimate · {plan.routeEstimate.status.replace(/_/g, " ")}</h3>
                  {["available", "partial"].includes(plan.routeEstimate.status) && Number.isFinite(plan.routeEstimate.distanceMeters) && (
                    <p className="mb-1">
                      {Math.round(plan.routeEstimate.distanceMeters / 1000)} km total driving distance; approximately {formatDriveDuration(plan.routeEstimate.duration)}. This is not a day-by-day schedule.
                    </p>
                  )}
                  {plan.routeEstimate.retrievedAt && <p className="small text-secondary mb-1">Source: {plan.routeEstimate.provider} · Retrieved {new Date(plan.routeEstimate.retrievedAt).toLocaleString()}</p>}
                  {plan.routeEstimate.status === "not_requested" && <p className="mb-0">No road estimate was requested for this guest trip plan. The travel allowance below is only a planning scenario.</p>}
                  {plan.routeEstimate.status === "unavailable" && <p className="mb-0">Road distances and travel times are unavailable; straight-line distances are not driving estimates.</p>}
                  {plan.routeEstimate.status === "error" && <p className="mb-0">The road estimate request failed. The draft is retained, but no road estimate is available.</p>}
                  {plan.warnings.length > 0 && <ul className="mb-0 mt-2">{plan.warnings.map((warning, index) => <li key={`${index}-${warning}`}>{warning}</li>)}</ul>}
                </div>
              </div>
              {session && !previewOnly ? (
                <div className="d-flex flex-wrap gap-2 mb-4">
                  <label className="visually-hidden" htmlFor="trip-name">Journey name</label>
                  <input id="trip-name" className="form-control" style={{ maxWidth: "18rem" }} maxLength="180" value={tripName} placeholder={`${selectedState} ${tripType} journey`} onChange={(event) => setTripName(event.target.value)} />
                  <button type="button" className="btn btn-forest" disabled={isSaving} onClick={save}>
                    {isSaving ? "Saving…" : editingTripId ? "Update saved trip" : "Save this trip"}
                  </button>
                  {editingTripId && (
                    <Link
                      className="btn btn-outline-forest"
                      to="/planner"
                      onClick={() => {
                        setEditingTripId("");
                        setTripName("");
                        setPlan(null);
                        setSelectedOrigin(null);
                        setRequiredDestinationIds([]);
                      }}
                    >
                      Start a new trip
                    </Link>
                  )}
                  <Link className="btn btn-outline-forest" to="/offers">View admin-published prices</Link>
                  <Link className="btn btn-outline-forest" to="/map" state={{ plan }}>View this journey on the map</Link>
                </div>
              ) : previewOnly ? (
                <p className="text-secondary">This draft is not saved to your account. Sign in to save your journey.</p>
              ) : null}
              {previewOnly && <Link className="btn btn-outline-forest mb-4" to="/map" state={{ plan }}>View this sample on the map</Link>}
              <div className="d-flex flex-wrap gap-2 mb-4"><Link className="btn btn-outline-forest" to="/budget">Review trip budget</Link><Link className="btn btn-outline-forest" to="/bookings">Booking checklist</Link></div>
              <ItineraryTimeline days={plan.days} legs={plan.legs} />
              {session && (
                <form className="card border-0 shadow-sm p-4 mt-4" onSubmit={sendToCurator}>
                  <h3 className="h5">Ask a trip curator to review this plan</h3>
                  <p className="small text-secondary">This sends your trip plan to the admin team as an inquiry. It does not book tickets or hotels and does not take payment.</p>
                  <label className="form-label">Phone number (optional)
                    <input className="form-control" type="tel" maxLength="30" value={contactPhone} onChange={(event) => setContactPhone(event.target.value)} />
                  </label>
                  <label className="form-label">Message (optional)
                    <textarea className="form-control" rows="2" maxLength="2000" value={curatorNote} onChange={(event) => setCuratorNote(event.target.value)} />
                  </label>
                  {requestMessage && <p className="small text-secondary" role="status">{requestMessage}</p>}
                  <button className="btn btn-forest align-self-start" type="submit" disabled={isSubmittingRequest}>
                    {isSubmittingRequest ? "Sending request..." : "Send to trip curator"}
                  </button>
                </form>
              )}
            </>
          ) : (
            <div className="empty-planner text-center"><div className="display-3">🗺️</div><h3>Start with a draft</h3><p className="text-secondary">Search for a public starting place, select any must-visits, then create an illustrative plan. Route feasibility and schedules remain unverified.</p></div>
          )}
        </section>
      </div>
    </main>
  );
}
