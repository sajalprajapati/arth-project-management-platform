import { useCallback, useEffect, useState } from "react";

import EmptyState from "../components/EmptyState";
import ErrorState from "../components/ErrorState";
import Loader from "../components/Loader";
import Pagination from "../components/Pagination";
import TaskCard from "../components/TaskCard";
import TaskFilters from "../components/TaskFilters";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { useToast } from "../hooks/useToast";
import { extractErrorMessage } from "../services/api";
import { listTasks, updateTask } from "../services/tasksApi";
import { PAGE_SIZE } from "../utils/constants";

const INITIAL_FILTERS = { search: "", status: "", priority: "", assignedToMe: true };

export default function MyTasksPage() {
  const { notifySuccess, notifyError } = useToast();
  const [taskPage, setTaskPage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [page, setPage] = useState(1);
  const [busyTaskId, setBusyTaskId] = useState(null);
  const debouncedSearch = useDebouncedValue(filters.search, 400);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = { page, limit: PAGE_SIZE };
      if (debouncedSearch.trim()) params.search = debouncedSearch.trim();
      if (filters.status) params.status = filters.status;
      if (filters.priority) params.priority = filters.priority;
      if (filters.assignedToMe) params.assigned_to_me = true;
      setTaskPage(await listTasks(params));
    } catch (requestError) {
      setError(extractErrorMessage(requestError, "Your tasks could not be loaded."));
    } finally {
      setLoading(false);
    }
  }, [page, debouncedSearch, filters.status, filters.priority, filters.assignedToMe]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, filters.status, filters.priority, filters.assignedToMe]);

  async function handleStatusChange(task, status) {
    setBusyTaskId(task.id);
    try {
      await updateTask(task.id, { status });
      notifySuccess(`"${task.title}" moved to ${status}.`);
      await load();
    } catch (requestError) {
      notifyError(extractErrorMessage(requestError, "The task status could not be updated."));
    } finally {
      setBusyTaskId(null);
    }
  }

  const tasks = taskPage?.items || [];

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>My tasks</h1>
          <p className="muted">
            Tasks across every project you belong to. Clear the filter to see all of them.
          </p>
        </div>
      </header>

      <TaskFilters
        filters={filters}
        onChange={(partial) => setFilters((current) => ({ ...current, ...partial }))}
        onReset={() => setFilters({ ...INITIAL_FILTERS, assignedToMe: false })}
      />

      {loading ? <Loader label="Loading tasks…" /> : null}
      {error ? <ErrorState message={error} onRetry={load} /> : null}

      {!loading && !error && tasks.length === 0 ? (
        <EmptyState
          title="No tasks found"
          description="Nothing matches the current filters. Try resetting them."
        />
      ) : null}

      {tasks.length > 0 ? (
        <>
          <div className="card-grid">
            {tasks.map((task) => (
              <TaskCard
                key={task.id}
                task={task}
                showProject
                onStatusChange={handleStatusChange}
                busy={busyTaskId === task.id}
              />
            ))}
          </div>
          <Pagination
            page={taskPage.page}
            totalPages={taskPage.total_pages}
            total={taskPage.total}
            onChange={setPage}
          />
        </>
      ) : null}
    </div>
  );
}
