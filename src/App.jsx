import { lazy, Suspense, useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import SiteNav from "./components/SiteNav.jsx";
import HomePage from "./pages/HomePage.jsx";
import ToursPage from "./pages/ToursPage.jsx";
import PlannerPage from "./pages/PlannerPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import RegisterPage from "./pages/RegisterPage.jsx";
import VerifyOtp from "./pages/VerifyOtp.jsx";
import TripsPage from "./pages/TripsPage.jsx";
import { setSession } from "./storage.jsx";
import api, { apiError } from "./api.js";

const DestinationDetailPage = lazy(() => import("./pages/DestinationDetailPage.jsx"));
const ResearchReviewPage = lazy(() => import("./pages/ResearchReviewPage.jsx"));
const BudgetPage = lazy(() => import("./pages/BudgetPage.jsx"));
const BookingsPage = lazy(() => import("./pages/BookingsPage.jsx"));
const ExpensesPage = lazy(() => import("./pages/ExpensesPage.jsx"));
const MapPage = lazy(() => import("./pages/MapPage.jsx"));
const OffersPage = lazy(() => import("./pages/OffersPage.jsx"));
const AdminPage = lazy(() => import("./pages/AdminPage.jsx"));
const SavedTripPage = lazy(() => import("./pages/SavedTripPage.jsx"));

function DemoAccountNotice() {
  return <main className="container py-5"><h1>Accounts are not enabled in the public demo</h1><p>You can still explore destinations, browse the map, and preview a three-day journey.</p><a className="btn btn-forest" href="/planner">Plan a journey</a></main>;
}

export default function App() {
  const [destinations, setDestinations] = useState([]);
  const [destinationsLoaded, setDestinationsLoaded] = useState(false);
  const [tripTypes, setTripTypes] = useState([]);
  const [apiErrorMessage, setApiErrorMessage] = useState("");
  const [publicDemo, setPublicDemo] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get("/api/destinations").then((response) => response.data),
      api.get("/api/trip-types").then((response) => response.data)
    ]).then(([destinationData, tripTypeData]) => {
      if (!Array.isArray(destinationData) || !Array.isArray(tripTypeData)) {
        throw new Error("The Flask API did not return catalogue JSON.");
      }
      setDestinations(destinationData);
      setDestinationsLoaded(true);
      setTripTypes(tripTypeData);
      setApiErrorMessage("");
    }).catch((error) => {
      setDestinations([]);
      setDestinationsLoaded(true);
      setTripTypes([]);
      setApiErrorMessage(apiError(error, "The destination catalogue could not be loaded. Please try again later."));
    });

    api.get("/api/config").then(({ data }) => { if (active) setPublicDemo(data.publicDemo === true); }).catch(() => {});

    api.get("/api/auth/session")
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
      <SiteNav publicDemo={publicDemo} />
      {publicDemo && <div className="alert alert-info rounded-0 mb-0 text-center" role="status">Public demo: explore destinations and preview journeys. Accounts, saved trips and live integrations are not enabled yet.</div>}
      {apiErrorMessage && <div className="alert alert-danger rounded-0 mb-0 text-center" role="alert">{apiErrorMessage}</div>}
      <Suspense fallback={<div className="container py-5 text-center" role="status">Loading page...</div>}>
        <Routes>
          <Route path="/" element={<HomePage tripTypes={tripTypes} />} />
          <Route path="/tours" element={<ToursPage destinations={destinations} />} />
          <Route path="/destinations/:destinationId" element={<DestinationDetailPage destinations={destinations} loading={!destinationsLoaded} />} />
          <Route path="/map" element={<MapPage destinations={destinations} />} />
          <Route path="/planner" element={<PlannerPage destinations={destinations} />} />
          <Route path="/login" element={publicDemo ? <DemoAccountNotice /> : <LoginPage />} />
          <Route path="/register" element={publicDemo ? <DemoAccountNotice /> : <RegisterPage />} />
          <Route path="/verifyotp" element={publicDemo ? <DemoAccountNotice /> : <VerifyOtp />} />
          <Route path="/trips/:tripId" element={<SavedTripPage />} />
          <Route path="/trips" element={<TripsPage />} />
          <Route path="/bucketlist" element={<TripsPage />} />
          <Route path="/budget" element={<BudgetPage />} />
          <Route path="/bookings" element={<BookingsPage />} />
          <Route path="/expenses" element={<ExpensesPage />} />
          <Route path="/offers" element={<OffersPage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route path="/review" element={<ResearchReviewPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </>
  );
}
