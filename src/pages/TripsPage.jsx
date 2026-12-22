import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  deleteTrip,
  duplicateTrip,
  fetchBucketList,
  fetchSavedTrips,
  getBucketList,
  getTrips,
  importLocalSaves,
  toggleBucketList,
  useSession
} from "../storage.jsx";

export default function TripsPage() {
  const session = useSession();
  const [trips, setTrips] = useState([]);
  const [bucketList, setBucketList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [actionError, setActionError] = useState("");
  const [notice, setNotice] = useState("");
  const [confirmDeleteTripId, setConfirmDeleteTripId] = useState("");
  const [busyAction, setBusyAction] = useState("");

  useEffect(() => {
    let active = true;
    if (!session) {
      setTrips([]);
      setBucketList([]);
      setLoading(false);
      setLoadError("");
      return () => { active = false; };
    }

    setLoading(true);
    setLoadError("");
    Promise.allSettled([fetchSavedTrips(), fetchBucketList()]).then((results) => {
      if (!active) return;
      const errors = [];
      if (results[0].status === "fulfilled") setTrips(results[0].value);
      else errors.push(results[0].reason.message);
      if (results[1].status === "fulfilled") setBucketList(results[1].value);
      else errors.push(results[1].reason.message);
      setLoadError(errors.join(" "));
      setLoading(false);
    });
    return () => { active = false; };
  }, [session?.id]);

  if (!session) {
    return (
      <main className="container auth-shell text-center">
        <h1>Sign in to see your trips</h1>
        <p className="text-secondary">Saved journeys and bucket-list places are stored with your account.</p>
        <Link className="btn btn-forest" to="/login">Log in</Link>
      </main>
    );
  }

  const remotePlanIds = new Set(trips.map((trip) => trip.plan?.planId).filter(Boolean));
  const browserOnlyTrips = getTrips().filter((trip) => !remotePlanIds.has(trip.plan?.planId));
  const importableTrips = browserOnlyTrips.filter((trip) => trip.plan);
  const browserOnlyBucketList = getBucketList().filter(
    (item) => !bucketList.some((saved) => saved.destinationId === (item.destinationId || item.id))
  );
  const canImport = importableTrips.length > 0 || browserOnlyBucketList.length > 0;

  async function refreshSavedData() {
    const [savedTrips, savedPlaces] = await Promise.all([fetchSavedTrips(), fetchBucketList()]);
    setTrips(savedTrips);
    setBucketList(savedPlaces);
  }

  async function handleDelete(trip) {
    setBusyAction(trip.id);
    setActionError("");
    try {
      await deleteTrip(trip.id, trip.plan?.planId);
      setTrips((current) => current.filter((item) => item.id !== trip.id));
      setConfirmDeleteTripId("");
      setNotice("Trip deleted.");
    } catch (error) {
      setActionError(error.message);
    } finally {
      setBusyAction("");
    }
  }

  async function handleDuplicate(trip) {
    setBusyAction(trip.id);
    setActionError("");
    try {
      const copy = await duplicateTrip(trip.id);
      setTrips((current) => [copy, ...current]);
      setNotice("A copy was created. Its saved route estimate was cleared.");
    } catch (error) {
      setActionError(error.message);
    } finally {
      setBusyAction("");
    }
  }

  async function handleRemovePlace(destination) {
    setBusyAction(destination.destinationId);
    setActionError("");
    try {
      await toggleBucketList(destination, true);
      setBucketList((current) => current.filter((item) => item.destinationId !== destination.destinationId));
      setNotice("Destination removed from your bucket list.");
    } catch (error) {
      setActionError(error.message);
    } finally {
      setBusyAction("");
    }
  }

  async function handleImport() {
    setBusyAction("import");
    setActionError("");
    setNotice("");
    try {
      const imported = await importLocalSaves(importableTrips, browserOnlyBucketList);
      await refreshSavedData();
      setNotice(`Imported ${imported.trips} trip(s) and ${imported.destinations} destination(s) from this browser.`);
    } catch (error) {
      setActionError(`${error.message} You can retry; imports are safe to repeat.`);
    } finally {
      setBusyAction("");
    }
  }

  return (
    <main className="container py-5">
      <header className="mb-5">
        <p className="section-label">Your journey shelf</p>
        <h1>Saved trips and bucket list</h1>
        <p className="text-secondary">Saved on your account and available after signing in on another device.</p>
      </header>
      {loading && <p role="status">Loading your saved journeys…</p>}
      {loadError && <p className="alert alert-danger" role="alert">{loadError}</p>}
      {actionError && <p className="alert alert-danger" role="alert">{actionError}</p>}
      {notice && <p className="alert alert-success" role="status">{notice}</p>}
      {canImport && (
        <aside className="alert alert-info" role="note">
          <p className="mb-2">
            This browser contains older local-only saves. Importing copies them to your account; it does not delete the browser copy.
          </p>
          <button type="button" className="btn btn-outline-forest btn-sm" disabled={busyAction === "import"} onClick={handleImport}>
            {busyAction === "import" ? "Importing…" : "Import browser-only saves"}
          </button>
        </aside>
      )}
      {browserOnlyTrips.some((trip) => !trip.plan) && (
        <p className="small text-secondary">
          Some older browser-only trip summaries do not contain a versioned plan and cannot be imported.
        </p>
      )}
      <section className="mb-5">
        <h2 className="h3">Saved trips</h2>
        <div className="row g-4">
          {trips.length ? trips.map((trip) => (
            <div className="col-12 col-md-6" key={trip.id}>
              <article className="card h-100 shadow-sm border-0"><div className="card-body">
                <h3 className="h4">{trip.name}</h3>
                <p className="text-secondary">{trip.days} days · {trip.state} · {trip.tripType}</p>
                <p>{trip.itinerary.filter((day) => day.destinationId).map((day) => day.location).join(" → ") || "No destination stops assigned"}</p>
                <div className="d-flex flex-wrap gap-2">
                  <Link className="btn btn-outline-forest btn-sm" to={`/trips/${encodeURIComponent(trip.id)}`}>Trip costs & expenses</Link>
                  <Link className="btn btn-forest btn-sm" to={`/planner?tripId=${encodeURIComponent(trip.id)}`}>Open and edit</Link>
                  <Link className="btn btn-outline-forest btn-sm" to="/map" state={{ plan: trip.plan }}>View map</Link>
                  <button type="button" className="btn btn-outline-forest btn-sm" disabled={busyAction === trip.id} onClick={() => handleDuplicate(trip)}>
                    {busyAction === trip.id ? "Working…" : "Duplicate"}
                  </button>
                  <button type="button" className="btn btn-outline-danger btn-sm" onClick={() => setConfirmDeleteTripId(trip.id)}>
                    Delete
                  </button>
                </div>
                {confirmDeleteTripId === trip.id && (
                  <div className="border rounded p-3 mt-3" role="group" aria-label={`Confirm deletion of ${trip.name}`}>
                    <p className="small mb-2">Delete this saved trip? This cannot be undone.</p>
                    <button type="button" className="btn btn-danger btn-sm me-2" disabled={busyAction === trip.id} onClick={() => handleDelete(trip)}>
                      Confirm delete
                    </button>
                    <button type="button" className="btn btn-outline-secondary btn-sm" onClick={() => setConfirmDeleteTripId("")}>Cancel</button>
                  </div>
                )}
              </div></article>
            </div>
          )) : !loading && !loadError && <p className="text-secondary">No account-saved trips yet. <Link to="/planner">Create your first itinerary</Link>.</p>}
        </div>
      </section>
      <section>
        <h2 className="h3">Bucket list</h2>
        <div className="row g-4">
          {bucketList.length ? bucketList.map((destination) => (
            <div className="col-12 col-md-6 col-lg-4" key={destination.destinationId}>
              <article className="card h-100 border-0 shadow-sm"><div className="card-body">
                <h3 className="h5">{destination.name}</h3>
                <p className="text-secondary mb-3">{destination.state} · {(destination.siteType || "site").replace(/_/g, " ")}</p>
                <p className="small text-warning-emphasis">Catalogue content has not been source-reviewed.</p>
                <div className="d-flex gap-2">
                  <Link className="btn btn-forest btn-sm" to={`/planner?destination=${encodeURIComponent(destination.destinationId)}`}>Plan this place</Link>
                  <button type="button" className="btn btn-outline-forest btn-sm" disabled={busyAction === destination.destinationId} onClick={() => handleRemovePlace(destination)}>Remove</button>
                </div>
              </div></article>
            </div>
          )) : !loading && !loadError && <p className="text-secondary">Your bucket list is empty. Add places from <Link to="/tours">Explore destinations</Link>.</p>}
        </div>
      </section>
    </main>
  );
}
