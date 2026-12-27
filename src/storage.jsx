import { useEffect, useState } from "react";
import api, { apiError } from "./api.js";

const SESSION_KEY = "yatra-session";
const TRIPS_KEY = "yatra-trips";
const BUCKET_KEY = "yatra-bucket-list";

function read(key, fallback) {
  try {
    const value = window.localStorage.getItem(key);
    return value ? JSON.parse(value) : fallback;
  } catch {
    return fallback;
  }
}

function write(key, value) {
  window.localStorage.setItem(key, JSON.stringify(value));
}

export function getSession() {
  return read(SESSION_KEY, null);
}

export function useSession() {
  const [session, setCurrentSession] = useState(getSession);

  useEffect(() => {
    function syncSession() {
      setCurrentSession(getSession());
    }

    window.addEventListener("yatra-session-change", syncSession);
    return () => window.removeEventListener("yatra-session-change", syncSession);
  }, []);

  return session;
}

export function setSession(user) {
  const session = user
    ? {
        id: user.userid || user.id,
        role: user.role || "user"
      }
    : null;

  if (session?.id) {
    write(SESSION_KEY, session);
  } else {
    window.localStorage.removeItem(SESSION_KEY);
  }

  window.dispatchEvent(new Event("yatra-session-change"));
  return session;
}

export async function logoutUser() {
  try {
    await api.post("/api/auth/logout");
  } catch (error) {
    throw new Error(apiError(error, "Could not log out. Please try again."));
  }
  setSession(null);
}

export function getTrips() {
  const session = getSession();
  if (!session) return [];
  return read(TRIPS_KEY, []).filter((trip) => trip.userId === session.id);
}

function updateLocalTripCache(trip) {
  const session = getSession();
  if (!session) throw new Error("Please log in before saving a trip.");
  const trips = read(TRIPS_KEY, []).filter((item) => (
    item.userId !== session.id
    || (item.id !== trip.id && item.plan?.planId !== trip.plan?.planId)
  ));
  write(TRIPS_KEY, [{ ...trip, userId: session.id }, ...trips]);
}

async function apiRequest(url, options = {}) {
  try {
    const response = await api.request({
      url,
      method: options.method || "GET",
      data: options.body ? JSON.parse(options.body) : undefined
    });
    return response.data;
  } catch (error) {
    throw new Error(apiError(error));
  }
}

export async function fetchSavedTrips() {
  return apiRequest("/api/saved-trips");
}

export async function fetchSavedTrip(id) {
  return apiRequest(`/api/saved-trips/${encodeURIComponent(id)}`);
}

export async function fetchTripExpenses(tripId) {
  return apiRequest(`/api/saved-trips/${encodeURIComponent(tripId)}/expenses`);
}

export async function saveTripExpense(tripId, expense, expenseId = null) {
  return apiRequest(
    `/api/saved-trips/${encodeURIComponent(tripId)}/expenses${expenseId ? `/${encodeURIComponent(expenseId)}` : ""}`,
    {
      method: expenseId ? "PUT" : "POST",
      body: JSON.stringify(expense)
    }
  );
}

export async function deleteTripExpense(tripId, expenseId) {
  return apiRequest(
    `/api/saved-trips/${encodeURIComponent(tripId)}/expenses/${encodeURIComponent(expenseId)}`,
    { method: "DELETE" }
  );
}

export async function saveTrip(trip, recordId = null) {
  const session = getSession();
  if (!session) throw new Error("Please log in before saving a trip.");
  const result = await apiRequest(
    recordId ? `/api/saved-trips/${encodeURIComponent(recordId)}` : "/api/saved-trips",
    {
      method: recordId ? "PUT" : "POST",
      body: JSON.stringify({ name: trip.name, plan: trip.plan })
    }
  );
  updateLocalTripCache({ ...result, userId: session.id });
  return result;
}

export async function duplicateTrip(id) {
  const result = await apiRequest(`/api/saved-trips/${encodeURIComponent(id)}/duplicate`, {
    method: "POST",
    body: "{}"
  });
  const session = getSession();
  if (session) updateLocalTripCache({ ...result, userId: session.id });
  return result;
}

export async function deleteTrip(id, planId) {
  const session = getSession();
  if (!session) throw new Error("Please log in before deleting a trip.");
  await apiRequest(`/api/saved-trips/${encodeURIComponent(id)}`, { method: "DELETE" });
  write(TRIPS_KEY, read(TRIPS_KEY, []).filter((trip) => (
    trip.userId !== session.id
    || (trip.id !== id && trip.plan?.planId !== planId)
  )));
}

export function getBucketList() {
  const session = getSession();
  if (!session) return [];
  return read(BUCKET_KEY, []).filter((item) => item.userId === session.id);
}

export async function fetchBucketList() {
  return apiRequest("/api/bucket-list");
}

export async function toggleBucketList(destination, currentlySaved = null) {
  const session = getSession();
  if (!session) throw new Error("Please log in before saving a destination.");
  const destinationId = destination.destinationId || destination.id;
  const bucketList = currentlySaved === null ? await fetchBucketList() : null;
  const exists = currentlySaved === null
    ? bucketList.some((item) => item.destinationId === destinationId)
    : currentlySaved;
  const items = read(BUCKET_KEY, []);
  if (exists) {
    await apiRequest(`/api/bucket-list/${encodeURIComponent(destinationId)}`, { method: "DELETE" });
    write(BUCKET_KEY, items.filter((item) => item.userId !== session.id || item.destinationId !== destinationId));
    return false;
  }
  await apiRequest("/api/bucket-list", {
    method: "POST",
    body: JSON.stringify({ destinationId })
  });
  write(BUCKET_KEY, [{ ...destination, destinationId, userId: session.id }, ...items]);
  return true;
}

export async function importLocalSaves(trips, bucketList) {
  for (const trip of trips) {
    if (!trip.plan) {
      throw new Error(`The local trip "${trip.name || "Untitled"}" has no versioned plan and cannot be imported.`);
    }
    const savedTrip = await apiRequest("/api/saved-trips", {
      method: "POST",
      body: JSON.stringify({ name: trip.name, plan: trip.plan })
    });
    const session = getSession();
    if (session) updateLocalTripCache({ ...savedTrip, userId: session.id });
  }
  for (const destination of bucketList) {
    const destinationId = destination.destinationId || destination.id;
    await apiRequest("/api/bucket-list", {
      method: "POST",
      body: JSON.stringify({ destinationId })
    });
  }
  return { trips: trips.length, destinations: bucketList.length };
}
