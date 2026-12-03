export default function FormField({ label, htmlFor, error, hint, children, required = false }) {
  return (
    <div className={error ? "form-field form-field-error" : "form-field"}>
      <label htmlFor={htmlFor}>
        {label}
        {required ? <span aria-hidden="true"> *</span> : null}
      </label>
      {children}
      {hint && !error ? <small className="form-hint">{hint}</small> : null}
      {error ? (
        <small className="form-error" role="alert">
          {error}
        </small>
      ) : null}
    </div>
  );
}
