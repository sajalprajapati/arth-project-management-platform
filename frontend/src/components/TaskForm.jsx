import { useState } from "react";

import FormField from "./FormField";
import { TASK_PRIORITIES, TASK_STATUSES } from "../utils/constants";
import { fromDateInputValue, toDateInputValue } from "../utils/format";
import { validateTask } from "../utils/validators";

export default function TaskForm({
  initialValues,
  members = [],
  onSubmit,
  onCancel,
  submitLabel = "Create task",
  includeStatus = false,
}) {
  const [values, setValues] = useState({
    title: initialValues?.title || "",
    description: initialValues?.description || "",
    assigneeId: initialValues?.assignee?.id ? String(initialValues.assignee.id) : "",
    priority: initialValues?.priority || "Medium",
    status: initialValues?.status || "Todo",
    dueDate: toDateInputValue(initialValues?.due_date),
  });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  function handleChange(field, value) {
    setValues((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: undefined }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const validationErrors = validateTask(values);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) return;

    const payload = {
      title: values.title.trim(),
      description: values.description.trim() ? values.description.trim() : null,
      assignee_id: values.assigneeId ? Number(values.assigneeId) : null,
      priority: values.priority,
      due_date: fromDateInputValue(values.dueDate),
    };
    if (includeStatus) payload.status = values.status;

    setSubmitting(true);
    try {
      await onSubmit(payload);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      <FormField label="Title" htmlFor="task-title" error={errors.title} required>
        <input
          id="task-title"
          type="text"
          value={values.title}
          maxLength={200}
          onChange={(event) => handleChange("title", event.target.value)}
          placeholder="Implement the login endpoint"
        />
      </FormField>

      <FormField
        label="Description"
        htmlFor="task-description"
        error={errors.description}
        hint="A description is required before a task can be marked as Completed."
      >
        <textarea
          id="task-description"
          rows={4}
          value={values.description}
          maxLength={5000}
          onChange={(event) => handleChange("description", event.target.value)}
          placeholder="What needs to be done?"
        />
      </FormField>

      <div className="form-grid">
        <FormField
          label="Assignee"
          htmlFor="task-assignee"
          hint="Only project members can be assigned."
        >
          <select
            id="task-assignee"
            value={values.assigneeId}
            onChange={(event) => handleChange("assigneeId", event.target.value)}
          >
            <option value="">Unassigned</option>
            {members.map((member) => (
              <option key={member.user.id} value={member.user.id}>
                {member.user.name}
              </option>
            ))}
          </select>
        </FormField>

        <FormField label="Priority" htmlFor="task-priority">
          <select
            id="task-priority"
            value={values.priority}
            onChange={(event) => handleChange("priority", event.target.value)}
          >
            {TASK_PRIORITIES.map((priority) => (
              <option key={priority} value={priority}>
                {priority}
              </option>
            ))}
          </select>
        </FormField>

        {includeStatus ? (
          <FormField label="Status" htmlFor="task-status-field">
            <select
              id="task-status-field"
              value={values.status}
              onChange={(event) => handleChange("status", event.target.value)}
            >
              {TASK_STATUSES.map((status) => (
                <option key={status} value={status}>
                  {status}
                </option>
              ))}
            </select>
          </FormField>
        ) : null}

        <FormField label="Due date" htmlFor="task-due-date" error={errors.dueDate}>
          <input
            id="task-due-date"
            type="date"
            value={values.dueDate}
            onChange={(event) => handleChange("dueDate", event.target.value)}
          />
        </FormField>
      </div>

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
