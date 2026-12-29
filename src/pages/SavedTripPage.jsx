import { rememberActivePlan } from "../legacy/journey.js";
import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api, { apiError } from "../api.js";
import {
  deleteTripExpense,
  fetchSavedTrip,
  fetchTripExpenses,
  saveTripExpense
} from "../storage.jsx";

const EXPENSE_CATEGORIES = [
  ["transport", "Transport"],
  ["lodging", "Lodging"],
  ["meals", "Meals"],
  ["entry_fees", "Entry fees"],
  ["donations", "Donations"],
  ["other", "Other"]
];

function localDateString() {
  const today = new Date();
  const month = String(today.getMonth() + 1).padStart(2, "0");
  const day = String(today.getDate()).padStart(2, "0");
  return `${today.getFullYear()}-${month}-${day}`;
}

function emptyExpense() {
  return {
    category: "transport",
    amount: "",
    currency: "INR",
    spentOn: localDateString(),
    note: ""
  };
}

function toMinorAmount(amount) {
  const [whole, fraction = ""] = String(amount).split(".");
  return BigInt(whole) * 100n + BigInt(fraction.padEnd(2, "0").slice(0, 2));
}

function formatMinorAmount(minorAmount) {
  const whole = minorAmount / 100n;
  const fraction = String(minorAmount % 100n).padStart(2, "0");
  return `${whole}.${fraction}`;
}

function formatDriveDuration(value) {
  const seconds = Number.parseFloat(String(value).replace(/s$/, ""));
  if (!Number.isFinite(seconds)) return "unavailable";
  const minutes = Math.round(seconds / 60);
  const hours = Math.floor(minutes / 60);
  return hours ? `${hours} hr ${minutes % 60} min` : `${minutes} min`;
}

function normalizePlace(value) {
  return String(value || "").trim().toLocaleLowerCase().replace(/\s+/g, " ");
}

function findMatchingOffers(offers, plan) {
  const exactLegs = (plan.legs || []).map((leg) => ({
    origin: normalizePlace(leg.origin?.name),
    destination: normalizePlace(leg.destination?.name)
  }));
  const destinationPlaces = (plan.stops || []).map((stop) => normalizePlace(stop.name));
  return offers.filter((offer) => {
    if (offer.service_type === "train" || offer.service_type === "bus") {
      const origin = normalizePlace(offer.origin);
      const destination = normalizePlace(offer.destination);
      return origin && destination && exactLegs.some((leg) => (
        leg.origin === origin && leg.destination === destination
      ));
    }
    if (offer.service_type === "hotel") {
      const destination = normalizePlace(offer.destination);
      return destination && destinationPlaces.includes(destination);
    }
    return false;
  });
}

function exportExpenses(expenses) {
  const cell=value=>{const text=String(value??"");return '"'+(/^[=+@-]/.test(text)?"'"+text:text).replaceAll('"','""')+'"';};
  const rows=[["Category","Amount","Currency","Date","Note"],...expenses.map(e=>[e.category,e.amount,e.currency,e.spentOn,e.note])];
  const url=URL.createObjectURL(new Blob([rows.map(row=>row.map(cell).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"})); const a=document.createElement("a");a.href=url;a.download="sacredmiles-expenses.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}

export default function SavedTripPage() {
  const { tripId } = useParams();
  const [trip, setTrip] = useState(null);
  const [expenses, setExpenses] = useState([]);
  const [offers, setOffers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [offerError, setOfferError] = useState("");
  const [expenseError, setExpenseError] = useState("");
  const [notice, setNotice] = useState("");
  const [form, setForm] = useState(emptyExpense);
  const [editingExpenseId, setEditingExpenseId] = useState("");
  const [confirmDeleteId, setConfirmDeleteId] = useState("");
  const [busyAction, setBusyAction] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setTrip(null);
    setExpenses([]);
    setOffers([]);
    setLoadError("");
    setOfferError("");
    setExpenseError("");
    setNotice("");
    Promise.all([fetchSavedTrip(tripId), fetchTripExpenses(tripId)])
      .then(([savedTrip, tripExpenses]) => {
        if (active) {
          setTrip(savedTrip);
          setExpenses(tripExpenses);
          setLoading(false);
        }
      })
      .catch((error) => {
        if (active) {
          setLoadError(error.message);
          setLoading(false);
        }
      });

    api.get("/api/offers")
      .then((response) => {
        if (active) {
          setOffers(response.data);
          setOfferError("");
        }
      })
      .catch((error) => {
        if (active) setOfferError(apiError(error, "Could not load current manual offers."));
      });

    return () => { active = false; };
  }, [tripId]);

  const totalsByCurrency = useMemo(() => expenses.reduce((totals, expense) => {
    const minorAmount = toMinorAmount(expense.amount);
    totals[expense.currency] = (totals[expense.currency] || 0n) + minorAmount;
    return totals;
  }, {}), [expenses]);

  const matchingOffers = trip ? findMatchingOffers(offers, trip.plan) : [];

  async function submitExpense(event) {
    event.preventDefault();
    setExpenseError("");
    setNotice("");
    setBusyAction("expense");
    try {
      const savedExpense = await saveTripExpense(trip.id, form, editingExpenseId || null);
      setExpenses((current) => editingExpenseId
        ? current.map((item) => item.id === savedExpense.id ? savedExpense : item)
        : [savedExpense, ...current]);
      setForm(emptyExpense());
      setEditingExpenseId("");
      setNotice(editingExpenseId ? "Expense updated." : "Expense added.");
    } catch (error) {
      setExpenseError(error.message);
    } finally {
      setBusyAction("");
    }
  }

  function editExpense(expense) {
    setExpenseError("");
    setNotice("");
    setEditingExpenseId(expense.id);
    setForm({
      category: expense.category,
      amount: expense.amount,
      currency: expense.currency,
      spentOn: expense.spentOn,
      note: expense.note || ""
    });
  }

  async function removeExpense(expenseId) {
    setBusyAction(expenseId);
    setExpenseError("");
    try {
      await deleteTripExpense(trip.id, expenseId);
      setExpenses((current) => current.filter((item) => item.id !== expenseId));
      setConfirmDeleteId("");
      setNotice("Expense deleted.");
    } catch (error) {
      setExpenseError(error.message);
    } finally {
      setBusyAction("");
    }
  }

  if (loading) {
    return <main className="container py-5"><p role="status">Loading saved journey…</p></main>;
  }

  if (loadError || !trip) {
    return (
      <main className="container py-5">
        <h1>Could not load this saved journey</h1>
        <p className="alert alert-danger" role="alert">{loadError || "Saved trip not found."}</p>
        <Link className="btn btn-outline-forest" to="/trips">Back to My journeys</Link>
        <Link className="btn btn-forest ms-2" to="/login">Log in</Link>
      </main>
    );
  }

  const routeEstimate = trip.plan.routeEstimate;

  return (
    <main className="container py-5">
      <nav aria-label="Breadcrumb" className="mb-4">
        <Link to="/trips">My journeys</Link>
        <span className="text-secondary"> / {trip.name}</span>
      </nav>
      <header className="d-flex flex-wrap justify-content-between align-items-start gap-3 mb-4">
        <div>
          <p className="section-label">Saved journey</p>
          <h1>{trip.name}</h1>
          <p className="text-secondary">{trip.days} days · {trip.state} · {trip.tripType}</p>
        </div>
        <div className="d-flex flex-wrap gap-2">
          <Link className="btn btn-outline-forest" to={`/planner?tripId=${encodeURIComponent(trip.id)}`}>Edit trip plan</Link>
          <Link className="btn btn-outline-forest" to="/budget" onClick={()=>rememberActivePlan(trip.plan)}>Trip budget</Link>
          <Link className="btn btn-outline-forest" to="/bookings" onClick={()=>rememberActivePlan(trip.plan)}>Booking checklist</Link>
          <Link className="btn btn-outline-forest" to="/map" state={{ plan: trip.plan }}>View map</Link>
          <Link className="btn btn-outline-secondary" to="/trips">Back to journeys</Link>
        </div>
      </header>

      <section className="card border-0 shadow-sm mb-4">
        <div className="card-body">
          <h2 className="h4">Travel estimates</h2>
          <p className="mb-1">Status: {routeEstimate.status.replace(/_/g, " ")}</p>
          {routeEstimate.distanceMeters != null && (
            <p className="mb-1">
              {Math.round(routeEstimate.distanceMeters / 1000)} km
              {routeEstimate.status === "partial" ? " across returned route legs" : " estimated driving distance"}
              {routeEstimate.duration
                ? ` · approximately ${formatDriveDuration(routeEstimate.duration)}${routeEstimate.status === "partial" ? " across returned route legs" : ""}`
                : ""}
            </p>
          )}
          {routeEstimate.retrievedAt && (
            <p className="small text-secondary mb-1">Source: {routeEstimate.provider} · Retrieved {new Date(routeEstimate.retrievedAt).toLocaleString()}</p>
          )}
          <p className="small text-secondary mb-0">
            These are route distance/time estimates, not monetary estimates. No verified financial cost rates are available for this trip.
          </p>
        </div>
      </section>

      <section className="card border-0 shadow-sm mb-4">
        <div className="card-body">
          <h2 className="h4">Matching manual offers</h2>
          <p className="small text-secondary">
            Only exact route-name matches are shown. Quotes are not live fares, are not added to your expense totals, and do not book anything.
          </p>
          {offerError && <p className="alert alert-warning" role="status">{offerError}</p>}
          {matchingOffers.length ? (
            <div className="row g-3">
              {matchingOffers.map((offer) => (
                <div className="col-12 col-md-6" key={offer.id}>
                  <article className="border rounded p-3 h-100">
                    <p className="small text-secondary mb-1">{offer.service_type} · {offer.origin || "—"} → {offer.destination || "—"}</p>
                    <h3 className="h6">{offer.title}</h3>
                    <p className="mb-1">{offer.currency} {offer.price}</p>
                    <p className="small text-secondary">Valid until {new Date(offer.valid_until).toLocaleString()}.</p>
                    <a href={offer.source_url} target="_blank" rel="noreferrer">Check quote source</a>
                  </article>
                </div>
              ))}
            </div>
          ) : !offerError && (
            <p className="text-secondary mb-0">
              No current manual offer exactly matches this trip’s route. <Link to="/offers">Browse all published offers</Link>.
            </p>
          )}
        </div>
      </section>

      <section className="card border-0 shadow-sm">
        <div className="card-body">
          <h2 className="h4" id="expenses">Actual expenses</h2>
          <button className="btn btn-outline-forest btn-sm mb-3" type="button" disabled={!expenses.length} onClick={() => exportExpenses(expenses)}>Export CSV</button>
          <p className="text-secondary">Record money actually spent. Totals are grouped by currency; SacredMiles does not convert currencies or mix these with route/offer estimates.</p>
          {Object.keys(totalsByCurrency).length > 0 && (
            <div className="alert alert-light border" aria-label="Actual expense totals">
              <strong>Actual spend:</strong>{" "}
              {Object.entries(totalsByCurrency).map(([currency, total]) => `${currency} ${formatMinorAmount(total)}`).join(" · ")}
            </div>
          )}
          {expenseError && <p className="alert alert-danger" role="alert">{expenseError}</p>}
          {notice && <p className="alert alert-success" role="status">{notice}</p>}
          <form className="row g-3 mb-4" onSubmit={submitExpense}>
            <div className="col-12 col-md-4">
              <label className="form-label" htmlFor="expense-category">Category</label>
              <select id="expense-category" className="form-select" value={form.category} onChange={(event) => setForm({ ...form, category: event.target.value })}>
                {EXPENSE_CATEGORIES.map(([value, label]) => <option value={value} key={value}>{label}</option>)}
              </select>
            </div>
            <div className="col-6 col-md-3">
              <label className="form-label" htmlFor="expense-amount">Amount</label>
              <input id="expense-amount" className="form-control" type="number" min="0.01" max="9999999999.99" step="0.01" required value={form.amount} onChange={(event) => setForm({ ...form, amount: event.target.value })} />
            </div>
            <div className="col-6 col-md-2">
              <label className="form-label" htmlFor="expense-currency">Currency</label>
              <input id="expense-currency" className="form-control" required minLength="3" maxLength="3" value={form.currency} onChange={(event) => setForm({ ...form, currency: event.target.value.toUpperCase() })} />
            </div>
            <div className="col-12 col-md-3">
              <label className="form-label" htmlFor="expense-date">Date spent</label>
              <input id="expense-date" className="form-control" type="date" required value={form.spentOn} onChange={(event) => setForm({ ...form, spentOn: event.target.value })} />
            </div>
            <div className="col-12">
              <label className="form-label" htmlFor="expense-note">Note (optional)</label>
              <input id="expense-note" className="form-control" maxLength="500" value={form.note} onChange={(event) => setForm({ ...form, note: event.target.value })} />
            </div>
            <div className="col-12 d-flex gap-2">
              <button type="submit" className="btn btn-forest" disabled={busyAction === "expense"}>
                {busyAction === "expense" ? "Saving…" : editingExpenseId ? "Update expense" : "Add expense"}
              </button>
              {editingExpenseId && (
                <button type="button" className="btn btn-outline-secondary" onClick={() => { setEditingExpenseId(""); setForm(emptyExpense()); }}>
                  Cancel edit
                </button>
              )}
            </div>
          </form>

          {expenses.length ? (
            <ul className="list-group">
              {expenses.map((expense) => (
                <li className="list-group-item" key={expense.id}>
                  <div className="d-flex flex-wrap justify-content-between gap-2">
                    <div>
                      <strong>{expense.currency} {expense.amount}</strong>
                      <span className="text-secondary"> · {EXPENSE_CATEGORIES.find(([value]) => value === expense.category)?.[1] || expense.category} · {expense.spentOn}</span>
                      {expense.note && <p className="small text-secondary mb-0">{expense.note}</p>}
                    </div>
                    <div className="d-flex gap-2 align-items-start">
                      <button type="button" className="btn btn-outline-forest btn-sm" onClick={() => editExpense(expense)}>Edit</button>
                      <button type="button" className="btn btn-outline-danger btn-sm" onClick={() => setConfirmDeleteId(expense.id)}>Delete</button>
                    </div>
                  </div>
                  {confirmDeleteId === expense.id && (
                    <div className="mt-2" role="group" aria-label="Confirm expense deletion">
                      <span className="small me-2">Delete this expense?</span>
                      <button type="button" className="btn btn-danger btn-sm me-2" disabled={busyAction === expense.id} onClick={() => removeExpense(expense.id)}>Confirm</button>
                      <button type="button" className="btn btn-outline-secondary btn-sm" onClick={() => setConfirmDeleteId("")}>Cancel</button>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-secondary mb-0">No actual expenses recorded for this trip yet.</p>
          )}
        </div>
      </section>
    </main>
  );
}
