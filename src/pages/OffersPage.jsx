import { useEffect, useState } from "react";
import api, { apiError } from "../api.js";

export default function OffersPage() {
  const [offers, setOffers] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api.get("/api/offers")
      .then((response) => {
        if (active) setOffers(response.data);
      })
      .catch((loadError) => {
        if (active) setError(apiError(loadError, "Could not load travel prices."));
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <main className="container py-5">
      <header className="mb-4">
        <p className="section-label">Admin-published prices</p>
        <h1>Travel offers</h1>
        <p className="text-secondary">Prices are entered by our trip team and may change. Check the source before booking.</p>
      </header>
      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {!error && offers.length === 0 && <p className="text-secondary">No current offers are available.</p>}
      <div className="row g-4">
        {offers.map((offer) => (
          <div className="col-12 col-md-6" key={offer.id}>
            <article className="card h-100 border-0 shadow-sm">
              <div className="card-body">
                <span className="badge text-bg-light mb-2">{offer.service_type}</span>
                <h2 className="h4">{offer.title}</h2>
                {(offer.origin || offer.destination) && (
                  <p className="text-secondary">{offer.origin || "—"} → {offer.destination || "—"}</p>
                )}
                {offer.description && <p>{offer.description}</p>}
                <p className="h5">{offer.currency} {offer.price}</p>
                {offer.valid_until && <p className="small text-secondary">Price valid until {new Date(offer.valid_until).toLocaleString()}.</p>}
                <div className="d-flex gap-3">
                  <a href={offer.source_url} target="_blank" rel="noreferrer">Price source</a>
                  {offer.booking_url && <a href={offer.booking_url} target="_blank" rel="noreferrer">Provider / search</a>}
                </div>
              </div>
            </article>
          </div>
        ))}
      </div>
    </main>
  );
}
