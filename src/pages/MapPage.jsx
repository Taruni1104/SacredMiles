import { useEffect, useState } from "react";
import MapView from "../components/MapView.jsx";
import { useLocation } from "react-router-dom";
import { fetchSavedTrips, getTrips, useSession } from "../storage.jsx";

export default function MapPage({ destinations }) {
  const session = useSession();
  const location = useLocation();
  const [savedTrip, setSavedTrip] = useState(null);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    let active = true;
    if (!session) {
      setSavedTrip(null);
      setLoadError("");
      return () => { active = false; };
    }
    setSavedTrip(getTrips()[0] || null);
    fetchSavedTrips()
      .then((trips) => {
        if (active) {
          setSavedTrip(trips[0] || null);
          setLoadError("");
        }
      })
      .catch((error) => {
        if (active) setLoadError(`Could not load your saved route. ${error.message}`);
      });
    return () => { active = false; };
  }, [session?.id]);

  const plan = location.state?.plan || savedTrip?.plan || null;
  const route = plan?.days || savedTrip?.itinerary || [];

  return (
    <main className="container py-5">
      <div className="text-center mb-4">
        <h1>{plan ? "Map for this journey" : "Explore destinations on the map"}</h1>
        {loadError && <p className="alert alert-warning" role="status">{loadError} Showing a browser-cached route if available.</p>}
        <p className="text-secondary">
          {plan
            ? plan.routeEstimate?.encodedPolyline
              ? "The solid route is provider-supplied road geometry. It does not represent a verified day-by-day schedule."
              : "The dashed route is schematic, connecting this plan's selected starting place and stops; it is not a road route."
            : savedTrip
              ? "Browse catalogue locations. The dashed line shows your latest saved journey and is schematic, not a road route."
              : "Browse catalogue locations. Select a destination marker to see its catalogue description."}
        </p>
      </div>
      <div className="card p-3 border-0 shadow-sm">
        <MapView
          destinations={destinations}
          route={route}
          origin={plan?.origin || null}
          routeEstimate={plan?.routeEstimate || null}
        />
      </div>
    </main>
  );
}
