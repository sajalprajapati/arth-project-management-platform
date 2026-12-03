import { useState } from "react";

import FormField from "./FormField";
import { validateProject } from "../utils/validators";

export default function ProjectForm({ initialValues, onSubmit, onCancel, submitLabel = "Save" }) {
  const [values, setValues] = useState({
    name: initialValues?.name || "",
    description: initialValues?.description || "",
  });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  function handleChange(field, value) {
    setValues((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: undefined }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const validationErrors = validateProject(values);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) return;

    setSubmitting(true);
    try {
      await onSubmit({
        name: values.name.trim(),
        description: values.description.trim() ? values.description.trim() : null,
      });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      <FormField label="Project name" htmlFor="project-name" error={errors.name} required>
        <input
          id="project-name"
          type="text"
          value={values.name}
          maxLength={150}
          onChange={(event) => handleChange("name", event.target.value)}
          placeholder="Billing platform revamp"
        />
      </FormField>

      <FormField
        label="Description"
        htmlFor="project-description"
        error={errors.description}
        hint="Optional. Describe the scope of the project."
      >
        <textarea
          id="project-description"
          rows={4}
          value={values.description}
          maxLength={5000}
          onChange={(event) => handleChange("description", event.target.value)}
          placeholder="What is this project about?"
        />
      </FormField>

      <div className="form-actions">
        {onCancel ? (
          <button type="button" className="btn btn-secondary" onClick={onCancel} disabled={submitting}>
            Cancel
          </button>
        ) : null}
        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? "Saving…" : submitLabel}
        </button>
      </div>
    </form>
  );
}
