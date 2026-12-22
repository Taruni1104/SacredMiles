import { lazy, Suspense, useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import SiteNav from "./components/SiteNav.jsx";
import HomePage from "./pages/HomePage.jsx";
import ToursPage from "./pages/ToursPage.jsx";
import DestinationDetailPage from "./pages/DestinationDetailPage.jsx";
import PlannerPage from "./pages/PlannerPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import RegisterPage from "./pages/RegisterPage.jsx";
import VerifyOtp from "./pages/VerifyOtp.jsx";
import TripsPage from "./pages/TripsPage.jsx";
import { setSession } from "./storage.jsx";
import api, { apiError } from "./api.js";

const MapPage = lazy(() => import("./pages/MapPage.jsx"));
const OffersPage = lazy(() => import("./pages/OffersPage.jsx"));
const AdminPage = lazy(() => import("./pages/AdminPage.jsx"));
const SavedTripPage = lazy(() => import("./pages/SavedTripPage.jsx"));

export default function App() {
  const [destinations, setDestinations] = useState([]);
  const [destinationsLoaded, setDestinationsLoaded] = useState(false);
  const [tripTypes, setTripTypes] = useState([]);
  const [apiErrorMessage, setApiErrorMessage] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get("/api/destinations").then((response) => response.data),
      api.get("/api/trip-types").then((response) => response.data)
    ]).then(([destinationData, tripTypeData]) => {
      if (!Array.isArray(destinationData) || !Array.isArray(tripTypeData)) {
        throw new Error("The local Flask API did not return catalogue JSON.");
      }
      setDestinations(destinationData);
      setDestinationsLoaded(true);
      setTripTypes(tripTypeData);
      setApiErrorMessage("");
    }).catch((error) => {
      setDestinations([]);
      setDestinationsLoaded(true);
      setTripTypes([]);
      setApiErrorMessage(`${apiError(error)} Make sure the Flask server is running on port 5000.`);
    });

    api.get("/session")
      .then((response) => {
        if (active) setSession(response.data.user);
      })
      .catch((error) => {
        if (active) {
          if (error.response?.status !== 401) setApiErrorMessage(apiError(error, "Could not verify your sign-in status."));
          setSession(null);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <>
      <SiteNav />
      {apiErrorMessage && <div className="alert alert-danger rounded-0 mb-0 text-center" role="alert">{apiErrorMessage}</div>}
      <Suspense fallback={<div className="container py-5 text-center" role="status">Loading page...</div>}>
        <Routes>
          <Route path="/" element={<HomePage tripTypes={tripTypes} />} />
          <Route path="/tours" element={<ToursPage destinations={destinations} />} />
          <Route path="/destinations/:destinationId" element={<DestinationDetailPage destinations={destinations} loading={!destinationsLoaded} />} />
          <Route path="/map" element={<MapPage destinations={destinations} />} />
          <Route path="/planner" element={<PlannerPage destinations={destinations} />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/verifyotp" element={<VerifyOtp />} />
          <Route path="/trips/:tripId" element={<SavedTripPage />} />
          <Route path="/trips" element={<TripsPage />} />
          <Route path="/offers" element={<OffersPage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </>
  );
}
