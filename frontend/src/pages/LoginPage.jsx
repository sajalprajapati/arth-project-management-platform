import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import FormField from "../components/FormField";
import { useAuth } from "../hooks/useAuth";
import { extractErrorMessage } from "../services/api";
import { validateLogin } from "../utils/validators";

export default function LoginPage() {
  const { signIn, isAuthenticated, sessionMessage, clearSessionMessage } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [values, setValues] = useState({ email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState(location.state?.notice || "");

  useEffect(() => {
    if (isAuthenticated) navigate("/dashboard", { replace: true });
  }, [isAuthenticated, navigate]);

  function handleChange(field, value) {
    setValues((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: undefined }));
    setFormError("");
    setNotice("");
    clearSessionMessage();
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const validationErrors = validateLogin(values);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) return;

    setSubmitting(true);
    setFormError("");
    try {
      await signIn({ email: values.email.trim().toLowerCase(), password: values.password });
      navigate(location.state?.from || "/dashboard", { replace: true });
    } catch (error) {
      setFormError(extractErrorMessage(error, "Unable to sign in with those details."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-card">
      <h2>Sign in</h2>
      <p className="muted">Use your registered email address and password.</p>

      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {sessionMessage ? <div className="alert alert-warning">{sessionMessage}</div> : null}
      {formError ? (
        <div className="alert alert-error" role="alert">
          {formError}
        </div>
      ) : null}

      <form className="form" onSubmit={handleSubmit} noValidate>
        <FormField label="Email" htmlFor="login-email" error={errors.email} required>
          <input
            id="login-email"
            type="email"
            autoComplete="email"
            value={values.email}
            onChange={(event) => handleChange("email", event.target.value)}
            placeholder="you@example.com"
          />
        </FormField>

        <FormField label="Password" htmlFor="login-password" error={errors.password} required>
          <input
            id="login-password"
            type="password"
            autoComplete="current-password"
            value={values.password}
            onChange={(event) => handleChange("password", event.target.value)}
            placeholder="••••••••"
          />
        </FormField>

        <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
          {submitting ? "Signing in…" : "Sign in"}
        </button>
      </form>

      <p className="muted small">
        No account yet? <Link to="/register">Create one</Link>
      </p>
    </div>
  );
}
