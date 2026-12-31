import { lazy, Suspense, useEffect, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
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
import offlineCatalogue from "./research/offline-catalogue.json";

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
  return <main className="container py-5"><h1>Accounts are not enabled in the public demo</h1><p>You can still explore destinations, browse the map, and plan a journey.</p><a className="btn btn-forest" href="/planner">Trip Planner</a></main>;
}

function OfflineNotice() {
  return <main className="container py-5"><h1>Internet connection needed</h1><p>Live trip planning and account features are available when you reconnect. You can still read SacredMiles destination stories offline.</p><Link className="btn btn-forest" to="/tours">Read destination stories</Link></main>;
}

export default function App() {
  const location = useLocation();
  const [online, setOnline] = useState(() => navigator.onLine);
  const [usingOfflineCatalogue, setUsingOfflineCatalogue] = useState(false);
  const [destinations, setDestinations] = useState([]);
  const [destinationsLoaded, setDestinationsLoaded] = useState(false);
  const [tripTypes, setTripTypes] = useState([]);
  const [apiErrorMessage, setApiErrorMessage] = useState("");
  const [publicDemo, setPublicDemo] = useState(false);

  useEffect(() => {
    const update = () => setOnline(navigator.onLine);
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    return () => { window.removeEventListener("online", update); window.removeEventListener("offline", update); };
  }, []);

  useEffect(() => {
    let active = true;
    const usePublicSnapshot = () => {
      if (!active) return;
      setDestinations(offlineCatalogue.destinations);
      setTripTypes(offlineCatalogue.tripTypes);
      setDestinationsLoaded(true);
      setUsingOfflineCatalogue(true);
    };
    if (!online) {
      usePublicSnapshot();
      setSession(null);
      setApiErrorMessage("");
      return () => { active = false; };
    }
    Promise.all([
      api.get("/api/destinations", { timeout: 10000 }).then((response) => response.data),
      api.get("/api/trip-types", { timeout: 10000 }).then((response) => response.data)
    ]).then(([destinationData, tripTypeData]) => {
      if (!Array.isArray(destinationData) || !Array.isArray(tripTypeData)) {
        throw new Error("The Flask API did not return catalogue JSON.");
      }
      if (!active) return;
      setUsingOfflineCatalogue(false);
      setDestinations(destinationData);
      setDestinationsLoaded(true);
      setTripTypes(tripTypeData);
      setApiErrorMessage("");
    }).catch((error) => {
      if (!active) return;
      usePublicSnapshot();
      setApiErrorMessage("");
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
  }, [online]);

  const canUseOfflineRoute = location.pathname === "/" || location.pathname === "/tours" || /^\/destinations\/[a-z0-9-]+\/?$/.test(location.pathname);

  return (
    <>
      <SiteNav publicDemo={publicDemo} offline={!online} />
      {usingOfflineCatalogue && <div className="alert alert-warning rounded-0 mb-0 text-center" role="status">Showing saved public destination guides. Connect to refresh current information; live services and film playback require internet.</div>}
      {publicDemo && <div className="alert alert-info rounded-0 mb-0 text-center" role="status">Public demo: explore destinations and preview journeys. Accounts, saved trips and live integrations are not enabled yet.</div>}
      {apiErrorMessage && <div className="alert alert-danger rounded-0 mb-0 text-center" role="alert">{apiErrorMessage}</div>}
      <Suspense fallback={<div className="container py-5 text-center" role="status">Loading page...</div>}>
        {!online && !canUseOfflineRoute ? <OfflineNotice /> : (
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
        </Routes>)}
      </Suspense>
    </>
  );
}
