import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { setSession } from "../storage.jsx";
import api, { apiError } from "../api.js";

function validPending(value) {
  return Boolean(
    value
    && typeof value.userEmail === "string"
    && ["login", "registration"].includes(value.purpose)
  );
}

async function readResponse(response, fallback) {
  const result = await response.json();
  if (!response.ok || result.status !== "success") {
    throw new Error(result.message || result.error || fallback);
  }
  return result;
}

export default function VerifyOtp() {
  const location = useLocation();
  const navigate = useNavigate();
  const routePending = validPending(location.state) ? location.state : null;
  const [pending, setPending] = useState(routePending);
  const [checkingPending, setCheckingPending] = useState(true);
  const [pendingError, setPendingError] = useState("");
  const [otp, setOtp] = useState("");
  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState("danger");
  const [loading, setLoading] = useState(false);
  const [resending, setResending] = useState(false);

  useEffect(() => {
    let active = true;
    api.get("/api/auth/otp/pending")
      .then((response) => {
        const result = response.data;
        if (active) {
          setPending({ userEmail: result.useremail, purpose: result.purpose });
          setPendingError("");
        }
      })
      .catch((error) => {
        if (active) {
          setPending(null);
          setPendingError(apiError(error, "No pending verification was found."));
        }
      })
      .finally(() => {
        if (active) setCheckingPending(false);
      });
    return () => { active = false; };
  }, [routePending?.userEmail, routePending?.purpose]);

  async function handleSubmit(event) {
    event.preventDefault();
    if (!pending) return;
    setMessage("");
    setLoading(true);
    try {
      const response = await api.post("/api/auth/otpverify", { otp, email: pending.userEmail, purpose: pending.purpose });
      const result = response.data;
      setSession(result.user);
      navigate("/trips");
    } catch (error) {
      setMessage(apiError(error, "Verification failed. Please try again."));
      setMessageType("danger");
    } finally {
      setLoading(false);
    }
  }

  async function handleResend() {
    setMessage("");
    setResending(true);
    try {
      const response = await api.post("/api/auth/otp/resend");
      setMessage(response.data.message);
      setMessageType("success");
    } catch (error) {
      setMessage(apiError(error, "Could not resend the verification code."));
      setMessageType("danger");
    } finally {
      setResending(false);
    }
  }

  if (checkingPending) {
    return <main className="container auth-shell"><p role="status">Checking verification status…</p></main>;
  }

  if (!pending) {
    return (
      <main className="container auth-shell">
        <section className="auth-card text-center">
          <div className="alert alert-danger" role="alert">
            {pendingError || "No verification is pending. Please start by logging in or registering."}
          </div>
          <Link className="btn btn-forest me-2" to="/login">Log in</Link>
          <Link className="btn btn-outline-forest" to="/register">Create account</Link>
        </section>
      </main>
    );
  }

  return (
    <main className="container auth-shell">
      <section className="auth-card">
        <p className="section-label">Email verification</p>
        <h1 className="display-5">Verify your code</h1>
        <p className="text-secondary">
          Enter the 6-character code sent to <strong>{pending.userEmail}</strong> to {pending.purpose === "login" ? "log in" : "finish creating your account"}.
        </p>

        <form onSubmit={handleSubmit} className="vstack gap-3">
          <label className="form-label">
            Verification code
            <input
              className="form-control text-center letter-spacing"
              type="text"
              autoComplete="one-time-code"
              autoCapitalize="characters"
              inputMode="text"
              pattern="[A-Za-z0-9]{6}"
              maxLength={6}
              required
              value={otp}
              onChange={(event) => setOtp(event.target.value.replace(/[^A-Za-z0-9]/g, "").toUpperCase())}
            />
          </label>
          {message && <div className={`alert alert-${messageType}`} role={messageType === "success" ? "status" : "alert"}>{message}</div>}
          {pendingError && <p className="small text-warning-emphasis" role="status">{pendingError}</p>}
          <button className="btn btn-forest btn-lg" type="submit" disabled={loading || resending}>
            {loading ? "Verifying..." : "Verify code"}
          </button>
          <button className="btn btn-outline-forest" type="button" onClick={handleResend} disabled={loading || resending}>
            {resending ? "Sending..." : "Resend code"}
          </button>
          <Link className="btn btn-link" to={pending.purpose === "login" ? "/login" : "/register"}>
            Back
          </Link>
        </form>
      </section>
    </main>
  );
}
