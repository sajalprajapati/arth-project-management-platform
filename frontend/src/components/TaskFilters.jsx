import { TASK_PRIORITIES, TASK_STATUSES } from "../utils/constants";

export default function TaskFilters({ filters, onChange, onReset, showAssignedToMe = true }) {
  return (
    <div className="filters">
      <div className="filters-search">
        <label className="sr-only" htmlFor="task-search">
          Search tasks
        </label>
        <input
          id="task-search"
          type="search"
          placeholder="Search tasks by title or description"
          value={filters.search}
          onChange={(event) => onChange({ search: event.target.value })}
        />
      </div>

      <div className="filters-controls">
        <label className="sr-only" htmlFor="filter-status">
          Filter by status
        </label>
        <select
          id="filter-status"
          value={filters.status}
          onChange={(event) => onChange({ status: event.target.value })}
        >
          <option value="">All statuses</option>
          {TASK_STATUSES.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>

        <label className="sr-only" htmlFor="filter-priority">
          Filter by priority
        </label>
        <select
          id="filter-priority"
          value={filters.priority}
          onChange={(event) => onChange({ priority: event.target.value })}
        >
          <option value="">All priorities</option>
          {TASK_PRIORITIES.map((priority) => (
            <option key={priority} value={priority}>
              {priority}
            </option>
          ))}
        </select>

        {showAssignedToMe ? (
          <label className="checkbox">
            <input
              type="checkbox"
              checked={filters.assignedToMe}
              onChange={(event) => onChange({ assignedToMe: event.target.checked })}
            />
            Assigned to me
          </label>
        ) : null}

        <button type="button" className="btn btn-ghost btn-small" onClick={onReset}>
          Reset
        </button>
      </div>
    </div>
  );
}
