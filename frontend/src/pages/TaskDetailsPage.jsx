import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import Badge from "../components/Badge";
import ConfirmDialog from "../components/ConfirmDialog";
import ErrorState from "../components/ErrorState";
import Loader from "../components/Loader";
import Modal from "../components/Modal";
import TaskForm from "../components/TaskForm";
import { TASK_STATUSES } from "../utils/constants";
import { useAuth } from "../hooks/useAuth";
import { useToast } from "../hooks/useToast";
import { extractErrorMessage } from "../services/api";
import { getProject } from "../services/projectsApi";
import { deleteTask, getTask, updateTask } from "../services/tasksApi";
import { formatDate, formatDateTime, isOverdue } from "../utils/format";

export default function TaskDetailsPage() {
  const { taskId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { notifySuccess, notifyError } = useToast();

  const [task, setTask] = useState(null);
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [statusBusy, setStatusBusy] = useState(false);
  const [showEditForm, setShowEditForm] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const loadedTask = await getTask(taskId);
      setTask(loadedTask);
      try {
        setProject(await getProject(loadedTask.project.id));
      } catch {
        setProject(null);
      }
    } catch (requestError) {
      setError(extractErrorMessage(requestError, "This task could not be loaded."));
    } finally {
      setLoading(false);
    }
  }, [taskId]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleStatusChange(status) {
    if (!task || task.status === status) return;
    setStatusBusy(true);
    try {
      const updated = await updateTask(task.id, { status });
      setTask(updated);
      notifySuccess(`Status changed to ${status}.`);
    } catch (requestError) {
      notifyError(extractErrorMessage(requestError, "The status could not be changed."));
    } finally {
      setStatusBusy(false);
    }
  }

  async function handleUpdate(payload) {
    try {
      const updated = await updateTask(task.id, payload);
      setTask(updated);
      notifySuccess("Task updated.");
      setShowEditForm(false);
    } catch (requestError) {
      notifyError(extractErrorMessage(requestError, "The task could not be updated."));
    }
  }

  async function handleDelete() {
    setActionBusy(true);
    try {
      await deleteTask(task.id);
      notifySuccess("Task deleted.");
      navigate(`/projects/${task.project.id}`, { replace: true });
    } catch (requestError) {
      notifyError(extractErrorMessage(requestError, "The task could not be deleted."));
    } finally {
      setActionBusy(false);
      setConfirmDelete(false);
    }
  }

  if (loading) {
    return (
      <div className="page">
        <Loader label="Loading task…" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="page">
        <ErrorState message={error} onRetry={load} />
        <Link className="link" to="/projects">
          Back to projects
        </Link>
      </div>
    );
  }

  const canEdit = task.creator.id === user?.id || task.assignee?.id === user?.id;
  const canDelete = Boolean(project?.is_owner) && task.status === "Todo";

  return (
    <div className="page">
      <nav className="breadcrumbs">
        <Link to="/projects">Projects</Link>
        <span aria-hidden="true">/</span>
        <Link to={`/projects/${task.project.id}`}>{task.project.name}</Link>
        <span aria-hidden="true">/</span>
        <span>{task.title}</span>
      </nav>

      <header className="page-header">
        <div>
          <h1>{task.title}</h1>
          <div className="badge-row">
            <Badge value={task.status} kind="status" />
            <Badge value={task.priority} kind="priority" />
          </div>
        </div>
        <div className="header-actions">
          {canEdit ? (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setShowEditForm(true)}
            >
              Edit task
            </button>
          ) : null}
          {canDelete ? (
            <button
              type="button"
              className="btn btn-danger"
              onClick={() => setConfirmDelete(true)}
            >
              Delete task
            </button>
          ) : null}
        </div>
      </header>

      {!canEdit ? (
        <div className="alert alert-warning">
          Only the task creator or its assignee can change this task.
        </div>
      ) : null}

      <div className="detail-layout">
        <section className="panel detail-main">
          <h2>Description</h2>
          <p className="task-description">
            {task.description || "No description has been added to this task yet."}
          </p>

          <h2>Status</h2>
          <div className="status-control">
            <label className="sr-only" htmlFor="task-detail-status">
              Change status
            </label>
            <select
              id="task-detail-status"
              value={task.status}
              disabled={!canEdit || statusBusy}
              onChange={(event) => handleStatusChange(event.target.value)}
            >
              {TASK_STATUSES.map((status) => (
                <option key={status} value={status}>
                  {status}
                </option>
              ))}
            </select>
            {statusBusy ? <Loader label="Saving…" inline /> : null}
          </div>
          <p className="muted small">
            A task can only be marked as Completed when it has an assignee and its title and
            description are filled in.
          </p>
        </section>

        <aside className="panel detail-side">
          <h2>Details</h2>
          <dl className="definition-list">
            <div>
              <dt>Project</dt>
              <dd>
                <Link to={`/projects/${task.project.id}`}>{task.project.name}</Link>
              </dd>
            </div>
            <div>
              <dt>Created by</dt>
              <dd>{task.creator.name}</dd>
            </div>
            <div>
              <dt>Assignee</dt>
              <dd>{task.assignee ? task.assignee.name : "Unassigned"}</dd>
            </div>
            <div>
              <dt>Priority</dt>
              <dd>{task.priority}</dd>
            </div>
            <div>
              <dt>Due date</dt>
              <dd className={isOverdue(task.due_date, task.status) ? "overdue" : undefined}>
                {formatDate(task.due_date)}
              </dd>
            </div>
            <div>
              <dt>Created at</dt>
              <dd>{formatDateTime(task.created_at)}</dd>
            </div>
            <div>
              <dt>Last updated</dt>
              <dd>{formatDateTime(task.updated_at)}</dd>
            </div>
          </dl>
        </aside>
      </div>

      {showEditForm ? (
        <Modal title="Edit task" onClose={() => setShowEditForm(false)} width={620}>
          <TaskForm
            initialValues={task}
            members={project?.members || []}
            onSubmit={handleUpdate}
            onCancel={() => setShowEditForm(false)}
            submitLabel="Save changes"
            includeStatus
          />
        </Modal>
      ) : null}

      {confirmDelete ? (
        <ConfirmDialog
          title="Delete this task?"
          message={`"${task.title}" will be removed permanently.`}
          confirmLabel="Delete task"
          busy={actionBusy}
          onConfirm={handleDelete}
          onCancel={() => setConfirmDelete(false)}
        />
      ) : null}
    </div>
  );
}
