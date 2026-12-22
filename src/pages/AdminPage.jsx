import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useSession } from "../storage.jsx";
import api, { apiError } from "../api.js";

const emptyOffer = {
  serviceType: "train",
  title: "",
  description: "",
  origin: "",
  destination: "",
  price: "",
  currency: "INR",
  sourceUrl: "",
  bookingUrl: "",
  validUntil: ""
};

export default function AdminPage() {
  const session = useSession();
  const [offers, setOffers] = useState([]);
  const [requests, setRequests] = useState([]);
  const [offer, setOffer] = useState(emptyOffer);
  const [requestDrafts, setRequestDrafts] = useState({});
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    const [offerData, requestData] = await Promise.all([
      api.get("/api/offers").then((response) => response.data),
      api.get("/api/admin/curator-requests").then((response) => response.data)
    ]);
    setOffers(offerData);
    setRequests(requestData);
    setRequestDrafts(Object.fromEntries(requestData.map((item) => [
      item.id,
      { status: item.status, adminNotes: item.admin_notes || "" }
    ])));
  }, []);

  useEffect(() => {
    if (session?.role !== "admin") return;
    loadData().catch((loadError) => setError(loadError.message));
  }, [session?.id, session?.role, loadData]);

  async function createOffer(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    setSaving(true);
    try {
      const payload = {
        ...offer,
        validUntil: offer.validUntil ? new Date(offer.validUntil).toISOString() : null
      };
      await api.post("/api/admin/offers", payload);
      setOffer(emptyOffer);
      setNotice("Price offer published.");
      await loadData();
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setSaving(false);
    }
  }

  async function deactivateOffer(id) {
    setError("");
    try {
      await api.delete(`/api/admin/offers/${encodeURIComponent(id)}`);
      await loadData();
    } catch (saveError) {
      setError(saveError.message);
    }
  }

  async function saveRequest(requestId) {
    const draft = requestDrafts[requestId];
    setError("");
    try {
      await api.patch(`/api/admin/curator-requests/${encodeURIComponent(requestId)}`, {
        status: draft.status,
        adminNotes: draft.adminNotes
      });
      setNotice("Trip request updated.");
      await loadData();
    } catch (saveError) {
      setError(saveError.message);
    }
  }

  if (!session) {
    return (
      <main className="container auth-shell text-center">
        <h1>Administrator sign in</h1>
        <p className="text-secondary">The initial admin account is created through the server bootstrap command.</p>
        <Link className="btn btn-forest" to="/login">Log in</Link>
      </main>
    );
  }
  if (session.role !== "admin") {
    return <main className="container auth-shell text-center"><h1>Admin access only</h1></main>;
  }

  return (
    <main className="container py-5">
      <header className="mb-5">
        <p className="section-label">Operations</p>
        <h1>Admin dashboard</h1>
        <p className="text-secondary">Manage published price quotes and trip-curator requests. These are inquiries, not confirmed bookings.</p>
      </header>
      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {notice && <div className="alert alert-success" role="status">{notice}</div>}

      <section className="mb-5">
        <h2 className="h3 mb-3">Publish a travel price</h2>
        <form className="card border-0 shadow-sm p-4" onSubmit={createOffer}>
          <div className="row g-3">
            <div className="col-12 col-md-4">
              <label className="form-label">Service type
                <select className="form-select" value={offer.serviceType} onChange={(event) => setOffer({ ...offer, serviceType: event.target.value })}>
                  <option value="train">Train</option><option value="bus">Bus</option><option value="hotel">Hotel</option>
                </select>
              </label>
            </div>
            <div className="col-12 col-md-8">
              <label className="form-label">Offer title
                <input className="form-control" required maxLength="180" value={offer.title} onChange={(event) => setOffer({ ...offer, title: event.target.value })} />
              </label>
            </div>
            <div className="col-12 col-md-6">
              <label className="form-label">Origin
                <input className="form-control" maxLength="180" value={offer.origin} onChange={(event) => setOffer({ ...offer, origin: event.target.value })} />
              </label>
            </div>
            <div className="col-12 col-md-6">
              <label className="form-label">Destination
                <input className="form-control" maxLength="180" value={offer.destination} onChange={(event) => setOffer({ ...offer, destination: event.target.value })} />
              </label>
            </div>
            <div className="col-12 col-md-4">
              <label className="form-label">Price
                <input className="form-control" type="number" min="0.01" step="0.01" required value={offer.price} onChange={(event) => setOffer({ ...offer, price: event.target.value })} />
              </label>
            </div>
            <div className="col-12 col-md-2">
              <label className="form-label">Currency
                <input className="form-control" required minLength="3" maxLength="3" value={offer.currency} onChange={(event) => setOffer({ ...offer, currency: event.target.value.toUpperCase() })} />
              </label>
            </div>
            <div className="col-12 col-md-6">
              <label className="form-label">Valid until (optional)
                <input className="form-control" type="datetime-local" required value={offer.validUntil} onChange={(event) => setOffer({ ...offer, validUntil: event.target.value })} />
              </label>
            </div>
            <div className="col-12">
              <label className="form-label">Description
                <textarea className="form-control" rows="2" maxLength="4000" value={offer.description} onChange={(event) => setOffer({ ...offer, description: event.target.value })} />
              </label>
            </div>
            <div className="col-12 col-md-6">
              <label className="form-label">Price source URL (HTTPS)
                <input className="form-control" type="url" required value={offer.sourceUrl} onChange={(event) => setOffer({ ...offer, sourceUrl: event.target.value })} />
              </label>
            </div>
            <div className="col-12 col-md-6">
              <label className="form-label">Booking / search URL (HTTPS)
                <input className="form-control" type="url" value={offer.bookingUrl} onChange={(event) => setOffer({ ...offer, bookingUrl: event.target.value })} />
              </label>
            </div>
          </div>
          <p className="small text-secondary mt-3">Enter a manually verified price and its source. IRCTC and Google search links do not provide live prices or complete bookings through this app.</p>
          <button className="btn btn-forest align-self-start" type="submit" disabled={saving}>{saving ? "Publishing..." : "Publish price"}</button>
        </form>

        <div className="row g-3 mt-2">
          {offers.map((item) => (
            <div className="col-12 col-md-6" key={item.id}>
              <article className="card card-body">
                <strong>{item.service_type}: {item.title}</strong>
                <span>{item.currency} {item.price} · source: <a href={item.source_url} target="_blank" rel="noreferrer">view</a></span>
                <button className="btn btn-outline-danger btn-sm align-self-start mt-2" onClick={() => deactivateOffer(item.id)}>Deactivate offer</button>
              </article>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="h3 mb-3">Trip-curator requests</h2>
        {requests.length === 0 && <p className="text-secondary">No trip requests yet.</p>}
        <div className="vstack gap-3">
          {requests.map((item) => {
            const draft = requestDrafts[item.id] || { status: item.status, adminNotes: item.admin_notes || "" };
            const trip = item.trip_data || {};
            const route = Array.isArray(trip.itinerary)
              ? trip.itinerary.map((day) => day.location).filter(Boolean).join(" → ")
              : "";
            return (
              <article className="card border-0 shadow-sm" key={item.id}>
                <div className="card-body">
                  <div className="d-flex flex-wrap justify-content-between gap-2">
                    <h3 className="h5">{item.trip_name}</h3>
                    <span className="small text-secondary">{new Date(item.created_at).toLocaleString()}</span>
                  </div>
                  <p className="mb-1">Traveler: {item.user_name} · <a href={`mailto:${encodeURIComponent(item.user_email)}?subject=${encodeURIComponent(`SacredMiles trip request ${item.id}`)}`}>{item.user_email}</a></p>
                  {item.contact_phone && <p className="mb-1">Phone: {item.contact_phone}</p>}
                  <p className="text-secondary">{trip.days} days · {trip.state} · {trip.tripType}{route && ` · ${route}`}</p>
                  {item.message && <p>{item.message}</p>}
                  <div className="row g-2 align-items-end">
                    <div className="col-12 col-md-3">
                      <label className="form-label">Status
                        <select className="form-select" value={draft.status} onChange={(event) => setRequestDrafts({ ...requestDrafts, [item.id]: { ...draft, status: event.target.value } })}>
                          <option value="pending">Pending</option><option value="contacted">Contacted</option><option value="closed">Closed</option>
                        </select>
                      </label>
                    </div>
                    <div className="col-12 col-md-7">
                      <label className="form-label">Admin notes
                        <input className="form-control" maxLength="4000" value={draft.adminNotes} onChange={(event) => setRequestDrafts({ ...requestDrafts, [item.id]: { ...draft, adminNotes: event.target.value } })} />
                      </label>
                    </div>
                    <div className="col-12 col-md-2">
                      <button className="btn btn-forest w-100" onClick={() => saveRequest(item.id)}>Save</button>
                    </div>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      </section>
    </main>
  );
}
