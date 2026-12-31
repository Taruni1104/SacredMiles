import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import InstallApp from "./InstallApp.jsx";
import { logoutUser, useSession } from "../storage.jsx";

export default function SiteNav({ publicDemo = false, offline = false }) {
  const session = useSession();
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function logout() {
    setError("");
    try {
      await logoutUser();
      navigate("/");
    } catch (logoutError) {
      setError(logoutError.message);
    }
  }

  return (
    <nav className="navbar navbar-expand-xl sticky-top site-nav">
      <div className="container">
        <Link className="brand-mark" to="/">SacredMiles</Link>
        <button className="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#siteNavigation" aria-controls="siteNavigation" aria-expanded="false" aria-label="Toggle navigation">
          <span className="navbar-toggler-icon" />
        </button>
        <div className="collapse navbar-collapse" id="siteNavigation">
          <div className="navbar-nav mx-auto gap-md-3">
            <NavLink className="nav-link" to="/tours">Discover</NavLink>
            <NavLink className="nav-link" to="/planner">Trip Planner</NavLink>
            <NavLink className="nav-link" to="/map">Map</NavLink>
            <NavLink className="nav-link" to="/budget">Budget</NavLink>
            <NavLink className="nav-link" to="/bookings">Bookings</NavLink>
            <NavLink className="nav-link" to="/expenses">Expenses</NavLink>
            <NavLink className="nav-link" to="/offers">Offers</NavLink>
          </div>
          <div className="d-flex flex-wrap align-items-center gap-3 mt-3 mt-md-0">
            <InstallApp />
            {offline ? <span className="badge text-bg-light">Offline</span> : session ? (
              <>
                <Link className="btn btn-link text-decoration-none text-forest p-0" to="/bucketlist">Saved places & journeys</Link>
                {session.role === "admin" && <><Link className="btn btn-link text-decoration-none text-forest p-0" to="/admin">Admin</Link><Link className="btn btn-link text-decoration-none text-forest p-0" to="/review">Review</Link></>}
                <button type="button" className="btn btn-outline-forest" onClick={logout}>Log out</button>
              </>
            ) : publicDemo ? (
              <span className="badge text-bg-light">Guest demo</span>
            ) : (
              <>
                <Link className="btn btn-link text-decoration-none text-forest p-0" to="/login">Log in</Link>
                <Link className="btn btn-forest" to="/register">Create account</Link>
              </>
            )}
          </div>
        </div>
        {error && <span className="text-danger small ms-2" role="alert">{error}</span>}
      </div>
    </nav>
  );
}
