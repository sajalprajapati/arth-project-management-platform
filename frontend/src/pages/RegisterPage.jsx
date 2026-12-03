import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import FormField from "../components/FormField";
import { useAuth } from "../hooks/useAuth";
import { extractErrorMessage } from "../services/api";
import { validateRegistration } from "../utils/validators";

export default function RegisterPage() {
  const { signUp } = useAuth();
  const navigate = useNavigate();

  const [values, setValues] = useState({
    name: "",
    email: "",
    password: "",
    confirmPassword: "",
  });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function handleChange(field, value) {
    setValues((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: undefined }));
    setFormError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const validationErrors = validateRegistration(values);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) return;

    setSubmitting(true);
    setFormError("");
    try {
      await signUp({
        name: values.name.trim(),
        email: values.email.trim().toLowerCase(),
        password: values.password,
      });
      navigate("/login", {
        replace: true,
        state: { notice: "Registration successful. You can sign in now." },
      });
    } catch (error) {
      setFormError(extractErrorMessage(error, "Unable to complete the registration."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-card">
      <h2>Create an account</h2>
      <p className="muted">Register to start creating projects and tasks.</p>

      {formError ? (
        <div className="alert alert-error" role="alert">
          {formError}
        </div>
      ) : null}

      <form className="form" onSubmit={handleSubmit} noValidate>
        <FormField label="Full name" htmlFor="register-name" error={errors.name} required>
          <input
            id="register-name"
            type="text"
            autoComplete="name"
            value={values.name}
            onChange={(event) => handleChange("name", event.target.value)}
            placeholder="Asha Rao"
          />
        </FormField>

        <FormField label="Email" htmlFor="register-email" error={errors.email} required>
          <input
            id="register-email"
            type="email"
            autoComplete="email"
            value={values.email}
            onChange={(event) => handleChange("email", event.target.value)}
            placeholder="you@example.com"
          />
        </FormField>

        <FormField
          label="Password"
          htmlFor="register-password"
          error={errors.password}
          hint="At least 8 characters, including one letter and one number."
          required
        >
          <input
            id="register-password"
            type="password"
            autoComplete="new-password"
            value={values.password}
            onChange={(event) => handleChange("password", event.target.value)}
            placeholder="••••••••"
          />
        </FormField>

        <FormField
          label="Confirm password"
          htmlFor="register-confirm-password"
          error={errors.confirmPassword}
          required
        >
          <input
            id="register-confirm-password"
            type="password"
            autoComplete="new-password"
            value={values.confirmPassword}
            onChange={(event) => handleChange("confirmPassword", event.target.value)}
            placeholder="••••••••"
          />
        </FormField>

        <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
          {submitting ? "Creating account…" : "Create account"}
        </button>
      </form>

      <p className="muted small">
        Already registered? <Link to="/login">Sign in</Link>
      </p>
    </div>
  );
}
