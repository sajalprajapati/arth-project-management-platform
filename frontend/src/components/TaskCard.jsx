import { Link } from "react-router-dom";

import Badge from "./Badge";
import { TASK_STATUSES } from "../utils/constants";
import { formatDate, isOverdue } from "../utils/format";

export default function TaskCard({
  task,
  onStatusChange,
  onDelete,
  canDelete = false,
  draggable = false,
  onDragStart,
  showProject = false,
  busy = false,
}) {
  return (
    <article
      className={`card task-card${busy ? " task-card-busy" : ""}`}
      draggable={draggable}
      onDragStart={draggable ? (event) => onDragStart?.(event, task) : undefined}
    >
      <header className="task-card-header">
        <h4>
          <Link to={`/tasks/${task.id}`}>{task.title}</Link>
        </h4>
        <Badge value={task.priority} kind="priority" />
      </header>

      {showProject ? (
        <p className="muted small">
          <Link to={`/projects/${task.project.id}`}>{task.project.name}</Link>
        </p>
      ) : null}

      <p className="task-card-description">{task.description || "No description yet."}</p>

      <dl className="task-card-meta">
        <div>
          <dt>Assignee</dt>
          <dd>{task.assignee ? task.assignee.name : "Unassigned"}</dd>
        </div>
        <div>
          <dt>Due</dt>
          <dd className={isOverdue(task.due_date, task.status) ? "overdue" : undefined}>
            {formatDate(task.due_date)}
          </dd>
        </div>
      </dl>

      <footer className="task-card-footer">
        <label className="sr-only" htmlFor={`task-status-${task.id}`}>
          Task status
        </label>
        <select
          id={`task-status-${task.id}`}
          value={task.status}
          disabled={busy || !onStatusChange}
          onChange={(event) => onStatusChange?.(task, event.target.value)}
        >
          {TASK_STATUSES.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>

        {canDelete ? (
          <button
            type="button"
            className="btn btn-danger btn-small"
            onClick={() => onDelete?.(task)}
            disabled={busy}
          >
            Delete
          </button>
        ) : null}
      </footer>
    </article>
  );
}
