import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api, { apiError } from "../api.js";

export default function LoginPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      await api.post("/api/auth/login", { email: form.email, password: form.password });
      navigate("/verifyotp", { state: { userEmail: form.email, purpose: "login" } });
    } catch (sendError) {
      setError(apiError(sendError, "Verification code could not be sent."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="container auth-shell">
      <section className="auth-card">
        <p className="section-label">Welcome back</p>
        <h1 className="display-5">Log in to SacredMiles</h1>
        <p className="text-secondary">Access your saved journeys and bucket list.</p>
        <form onSubmit={handleSubmit} className="vstack gap-3">
          <label className="form-label">Email<input className="form-control" type="email" required value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} /></label>
          <label className="form-label">Password<input className="form-control" type="password" required minLength="6" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} /></label>
          {error && <div className="alert alert-danger">{error}</div>}
          <button className="btn btn-forest btn-lg" type="submit" disabled={loading}>{loading ? "Sending code..." : "Continue"}</button>
        </form>
        <p className="mt-4 mb-0 text-secondary">New to SacredMiles? <Link to="/register">Create an account</Link></p>
      </section>
    </main>
  );
}
