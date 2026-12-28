"use client";

import { useState } from 'react';
import { Link } from 'react-router-dom';
import { readActiveItinerary } from '../legacy/journey.js';
import { BOOKING_STATUSES, createBookingChecklist } from '../legacy/lib/bookings';

function readItinerary() { return readActiveItinerary(); }

function readSavedBookings(checklist) {
    try {
        const saved = typeof window === 'undefined' ? null : JSON.parse(window.sessionStorage.getItem('sacredmiles-bookings:' + readActiveItinerary().planId) || 'null');
        if (!Array.isArray(saved)) return checklist;
        // Merge persisted statuses back onto the freshly generated checklist
        // so adding new itinerary days shows up while old choices are preserved.
        const statusMap = Object.fromEntries(saved.map(item => [item.id, item.status]));
        return checklist.map(item => statusMap[item.id] ? { ...item, status: statusMap[item.id] } : item);
    } catch {
        return checklist;
    }
}

export default function BookingsPage() {
    const [itinerary] = useState(readItinerary);
    const [bookings, setBookings] = useState(() => {
        const checklist = createBookingChecklist(readItinerary());
        return readSavedBookings(checklist);
    });

    const updateStatus = (id, status) => {
        const next = bookings.map(item => item.id === id ? { ...item, status } : item);
        setBookings(next);
        window.sessionStorage.setItem('sacredmiles-bookings:' + readActiveItinerary().planId, JSON.stringify(next));
    };

    return (
        <main className="container py-5">
            <header className="mb-5"><p className="section-label">Stay organized</p><h1 className="display-5">Booking checklist</h1><p className="text-secondary">Track your own research and confirmations. Statuses are manual and retained in this browser tab for your current draft; opening an external provider does not mark an item booked.</p></header>
            {itinerary.length === 0 ? <div className="alert alert-light border">Generate an itinerary in the <Link to="/planner">Planner</Link> to create booking tasks.</div> : <div className="vstack gap-3">{bookings.map(item => <article className="card border-0 shadow-sm" key={item.id}><div className="card-body d-flex flex-wrap justify-content-between gap-3 align-items-center"><div><span className="badge text-bg-light me-2">{item.type}</span><strong>{item.title}</strong><p className="small text-secondary mb-0 mt-1">{item.note}</p></div><label className="small">Status<select className="form-select form-select-sm mt-1" value={item.status} onChange={(event) => updateStatus(item.id, event.target.value)}>{BOOKING_STATUSES.map(status => <option key={status}>{status}</option>)}</select></label></div></article>)}</div>}
        </main>
    );
}
