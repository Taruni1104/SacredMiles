import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api, { apiError } from "../api.js";

export default function RegisterPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    try {
      setLoading(true);
      await api.post("/api/auth/register", { name: form.name, email: form.email, password: form.password });
      navigate("/verifyotp", { state: { userEmail: form.email, purpose: "registration" } });
    } catch (registerError) {
      setError(apiError(registerError, "Verification code could not be sent."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="container auth-shell">
      <section className="auth-card">
        <p className="section-label">Start your journey</p>
        <h1 className="display-5">Create your SacredMiles account</h1>
        <p className="text-secondary">Save itineraries and collect places you want to visit.</p>
        <form onSubmit={submit} className="vstack gap-3">
          <label className="form-label">Name<input className="form-control" required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} /></label>
          <label className="form-label">Email<input className="form-control" type="email" required value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} /></label>
          <label className="form-label">Password<input className="form-control" type="password" required minLength="12" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} /></label>
          {error && <div className="alert alert-danger">{error}</div>}
          <button className="btn btn-forest btn-lg" type="submit" disabled={loading}>{loading ? "Sending code..." : "Continue"}</button>
        </form>
        <p className="mt-4 mb-0 text-secondary">Already registered? <Link to="/login">Log in</Link></p>
        <small className="d-block mt-3 text-secondary">Account details are managed by the SacredMiles server.</small>
      </section>
    </main>
  );
}
