import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import ConfirmDialog from "../components/ConfirmDialog";
import EmptyState from "../components/EmptyState";
import ErrorState from "../components/ErrorState";
import Loader from "../components/Loader";
import MemberManager from "../components/MemberManager";
import Modal from "../components/Modal";
import Pagination from "../components/Pagination";
import ProjectForm from "../components/ProjectForm";
import TaskBoard from "../components/TaskBoard";
import TaskFilters from "../components/TaskFilters";
import TaskForm from "../components/TaskForm";
import { useAuth } from "../hooks/useAuth";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { useToast } from "../hooks/useToast";
import { extractErrorMessage } from "../services/api";
import {
  addMember,
  deleteProject,
  getProject,
  removeMember,
  updateProject,
} from "../services/projectsApi";
import { createTask, deleteTask, listProjectTasks, updateTask } from "../services/tasksApi";
import { PAGE_SIZE } from "../utils/constants";
import { formatDate } from "../utils/format";

const INITIAL_FILTERS = { search: "", status: "", priority: "", assignedToMe: false };

export default function ProjectDetailsPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { notifySuccess, notifyError } = useToast();

  const [project, setProject] = useState(null);
  const [projectLoading, setProjectLoading] = useState(true);
  const [projectError, setProjectError] = useState("");

  const [taskPage, setTaskPage] = useState(null);
  const [tasksLoading, setTasksLoading] = useState(true);
  const [tasksError, setTasksError] = useState("");

  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [page, setPage] = useState(1);
  const debouncedSearch = useDebouncedValue(filters.search, 400);

  const [showTaskForm, setShowTaskForm] = useState(false);
  const [showProjectForm, setShowProjectForm] = useState(false);
  const [confirmProjectDelete, setConfirmProjectDelete] = useState(false);
  const [taskToDelete, setTaskToDelete] = useState(null);
  const [memberToRemove, setMemberToRemove] = useState(null);
  const [busyTaskId, setBusyTaskId] = useState(null);
  const [memberBusy, setMemberBusy] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);

  const loadProject = useCallback(async () => {
    setProjectLoading(true);
    setProjectError("");
    try {
      setProject(await getProject(projectId));
    } catch (error) {
      setProjectError(extractErrorMessage(error, "This project could not be loaded."));
    } finally {
      setProjectLoading(false);
    }
  }, [projectId]);

  const loadTasks = useCallback(async () => {
    setTasksLoading(true);
    setTasksError("");
    try {
      const params = { page, limit: PAGE_SIZE };
      if (debouncedSearch.trim()) params.search = debouncedSearch.trim();
      if (filters.status) params.status = filters.status;
      if (filters.priority) params.priority = filters.priority;
      if (filters.assignedToMe) params.assigned_to_me = true;
      setTaskPage(await listProjectTasks(projectId, params));
    } catch (error) {
      setTasksError(extractErrorMessage(error, "The tasks could not be loaded."));
    } finally {
      setTasksLoading(false);
    }
  }, [projectId, page, debouncedSearch, filters.status, filters.priority, filters.assignedToMe]);

  useEffect(() => {
    loadProject();
  }, [loadProject]);

  useEffect(() => {
    loadTasks();
  }, [loadTasks]);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, filters.status, filters.priority, filters.assignedToMe]);

  const tasks = useMemo(() => taskPage?.items || [], [taskPage]);
  const isOwner = Boolean(project?.is_owner);

  function handleFilterChange(partial) {
    setFilters((current) => ({ ...current, ...partial }));
  }

  async function handleCreateTask(payload) {
    try {
      await createTask(projectId, payload);
      notifySuccess("Task created.");
      setShowTaskForm(false);
      await Promise.all([loadTasks(), loadProject()]);
    } catch (error) {
      notifyError(extractErrorMessage(error, "The task could not be created."));
    }
  }

  async function handleStatusChange(task, status) {
    if (task.status === status) return;
    setBusyTaskId(task.id);
    try {
      await updateTask(task.id, { status });
      notifySuccess(`"${task.title}" moved to ${status}.`);
      await Promise.all([loadTasks(), loadProject()]);
    } catch (error) {
      notifyError(extractErrorMessage(error, "The task status could not be updated."));
    } finally {
      setBusyTaskId(null);
    }
  }

  async function handleDeleteTask() {
    if (!taskToDelete) return;
    setActionBusy(true);
    try {
      await deleteTask(taskToDelete.id);
      notifySuccess("Task deleted.");
      setTaskToDelete(null);
      await Promise.all([loadTasks(), loadProject()]);
    } catch (error) {
      notifyError(extractErrorMessage(error, "The task could not be deleted."));
    } finally {
      setActionBusy(false);
    }
  }

  async function handleUpdateProject(payload) {
    try {
      await updateProject(projectId, payload);
      notifySuccess("Project updated.");
      setShowProjectForm(false);
      await loadProject();
    } catch (error) {
      notifyError(extractErrorMessage(error, "The project could not be updated."));
    }
  }

  async function handleDeleteProject() {
    setActionBusy(true);
    try {
      await deleteProject(projectId);
      notifySuccess("Project deleted.");
      navigate("/projects", { replace: true });
    } catch (error) {
      notifyError(extractErrorMessage(error, "The project could not be deleted."));
    } finally {
      setActionBusy(false);
      setConfirmProjectDelete(false);
    }
  }

  async function handleAddMember(email) {
    setMemberBusy(true);
    try {
      const members = await addMember(projectId, { email });
      setProject((current) => (current ? { ...current, members, member_count: members.length } : current));
      notifySuccess("Member added.");
      return true;
    } catch (error) {
      notifyError(extractErrorMessage(error, "The member could not be added."));
      return false;
    } finally {
      setMemberBusy(false);
    }
  }

  async function handleRemoveMember() {
    if (!memberToRemove) return;
    setMemberBusy(true);
    try {
      const members = await removeMember(projectId, memberToRemove.id);
      setProject((current) => (current ? { ...current, members, member_count: members.length } : current));
      notifySuccess("Member removed.");
      setMemberToRemove(null);
      await loadTasks();
    } catch (error) {
      notifyError(extractErrorMessage(error, "The member could not be removed."));
    } finally {
      setMemberBusy(false);
    }
  }

  if (projectLoading) {
    return (
      <div className="page">
        <Loader label="Loading project…" />
      </div>
    );
  }

  if (projectError) {
    return (
      <div className="page">
        <ErrorState message={projectError} onRetry={loadProject} />
        <Link className="link" to="/projects">
          Back to projects
        </Link>
      </div>
    );
  }

  return (
    <div className="page">
      <nav className="breadcrumbs">
        <Link to="/projects">Projects</Link>
        <span aria-hidden="true">/</span>
        <span>{project.name}</span>
      </nav>

      <header className="page-header">
        <div>
          <h1>{project.name}</h1>
          <p className="muted">{project.description || "No description provided."}</p>
          <p className="muted small">
            Owner: {project.owner.name} · Created {formatDate(project.created_at)} ·{" "}
            {project.task_count} task{project.task_count === 1 ? "" : "s"} ·{" "}
            {project.completed_task_count} completed
          </p>
        </div>
        <div className="header-actions">
          <button type="button" className="btn btn-primary" onClick={() => setShowTaskForm(true)}>
            New task
          </button>
          {isOwner ? (
            <>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setShowProjectForm(true)}
              >
                Edit project
              </button>
              <button
                type="button"
                className="btn btn-danger"
                onClick={() => setConfirmProjectDelete(true)}
              >
                Delete project
              </button>
            </>
          ) : null}
        </div>
      </header>

      <div className="detail-layout">
        <div className="detail-main">
          <TaskFilters
            filters={filters}
            onChange={handleFilterChange}
            onReset={() => setFilters(INITIAL_FILTERS)}
          />

          {tasksLoading ? <Loader label="Loading tasks…" /> : null}
          {tasksError ? <ErrorState message={tasksError} onRetry={loadTasks} /> : null}

          {!tasksLoading && !tasksError && tasks.length === 0 ? (
            <EmptyState
              title={
                filters.search || filters.status || filters.priority || filters.assignedToMe
                  ? "No tasks match these filters"
                  : "No tasks in this project yet"
              }
              description={
                filters.search || filters.status || filters.priority || filters.assignedToMe
                  ? "Adjust the search box or filters to see more tasks."
                  : "Create the first task to start tracking work."
              }
              action={
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => setShowTaskForm(true)}
                >
                  New task
                </button>
              }
            />
          ) : null}

          {tasks.length > 0 ? (
            <>
              <p className="muted small">
                Drag a card between columns, or use the status dropdown, to change its status.
              </p>
              <TaskBoard
                tasks={tasks}
                onStatusChange={handleStatusChange}
                onDelete={setTaskToDelete}
                canDeleteTask={(task) => isOwner && task.status === "Todo"}
                busyTaskId={busyTaskId}
              />
              <Pagination
                page={taskPage.page}
                totalPages={taskPage.total_pages}
                total={taskPage.total}
                onChange={setPage}
              />
            </>
          ) : null}
        </div>

        <div className="detail-side">
          <MemberManager
            members={project.members}
            canManage={isOwner}
            currentUserId={user?.id}
            onAdd={handleAddMember}
            onRemove={setMemberToRemove}
            busy={memberBusy}
          />
        </div>
      </div>

      {showTaskForm ? (
        <Modal title="Create a task" onClose={() => setShowTaskForm(false)} width={620}>
          <TaskForm
            members={project.members}
            onSubmit={handleCreateTask}
            onCancel={() => setShowTaskForm(false)}
          />
        </Modal>
      ) : null}

      {showProjectForm ? (
        <Modal title="Edit project" onClose={() => setShowProjectForm(false)}>
          <ProjectForm
            initialValues={project}
            onSubmit={handleUpdateProject}
            onCancel={() => setShowProjectForm(false)}
            submitLabel="Save changes"
          />
        </Modal>
      ) : null}

      {confirmProjectDelete ? (
        <ConfirmDialog
          title="Delete this project?"
          message="All tasks and memberships that belong to this project will be deleted as well. This cannot be undone."
          confirmLabel="Delete project"
          busy={actionBusy}
          onConfirm={handleDeleteProject}
          onCancel={() => setConfirmProjectDelete(false)}
        />
      ) : null}

      {taskToDelete ? (
        <ConfirmDialog
          title="Delete this task?"
          message={`"${taskToDelete.title}" will be removed permanently.`}
          confirmLabel="Delete task"
          busy={actionBusy}
          onConfirm={handleDeleteTask}
          onCancel={() => setTaskToDelete(null)}
        />
      ) : null}

      {memberToRemove ? (
        <ConfirmDialog
          title="Remove this member?"
          message={`${memberToRemove.name} will lose access to this project and will be unassigned from its tasks.`}
          confirmLabel="Remove member"
          busy={memberBusy}
          onConfirm={handleRemoveMember}
          onCancel={() => setMemberToRemove(null)}
        />
      ) : null}
    </div>
  );
}
