import { Link } from "react-router-dom";

import EmptyState from "../components/EmptyState";
import ErrorState from "../components/ErrorState";
import Loader from "../components/Loader";
import ProjectCard from "../components/ProjectCard";
import StatCard from "../components/StatCard";
import TaskCard from "../components/TaskCard";
import { useAsync } from "../hooks/useAsync";
import { useAuth } from "../hooks/useAuth";
import { fetchDashboardOverview } from "../services/dashboardApi";

export default function DashboardPage() {
  const { user } = useAuth();
  const { data, loading, error, reload } = useAsync(fetchDashboardOverview, []);

  if (loading) {
    return (
      <div className="page">
        <Loader label="Loading your dashboard…" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="page">
        <ErrorState message={error} onRetry={reload} />
      </div>
    );
  }

  const stats = data?.stats;
  const hasProjects = (data?.recent_projects || []).length > 0;

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Welcome back, {user?.name?.split(" ")[0] || "there"}</h1>
          <p className="muted">Here is the current state of the projects you are part of.</p>
        </div>
        <Link className="btn btn-primary" to="/projects">
          Go to projects
        </Link>
      </header>

      <section className="stat-grid">
        <StatCard label="Total projects" value={stats.total_projects} />
        <StatCard
          label="Active projects"
          value={stats.active_projects}
          tone="info"
          hint="Projects with at least one task that is not Completed"
        />
        <StatCard label="Total tasks" value={stats.total_tasks} />
        <StatCard label="Completed tasks" value={stats.completed_tasks} tone="success" />
        <StatCard
          label="Pending tasks"
          value={stats.pending_tasks}
          tone="warning"
          hint="Tasks whose status is not Completed"
        />
      </section>

      <section className="panel">
        <header className="panel-header">
          <h2>Recent projects</h2>
          <Link className="link" to="/projects">
            View all
          </Link>
        </header>
        {hasProjects ? (
          <div className="card-grid">
            {data.recent_projects.map((project) => (
              <ProjectCard key={project.id} project={project} />
            ))}
          </div>
        ) : (
          <EmptyState
            title="No projects yet"
            description="Create your first project to start adding members and tasks."
            action={
              <Link className="btn btn-primary" to="/projects">
                Create a project
              </Link>
            }
          />
        )}
      </section>

      <section className="panel">
        <header className="panel-header">
          <h2>Recent tasks</h2>
          <Link className="link" to="/my-tasks">
            View my tasks
          </Link>
        </header>
        {(data?.recent_tasks || []).length > 0 ? (
          <div className="card-grid">
            {data.recent_tasks.map((task) => (
              <TaskCard key={task.id} task={task} showProject />
            ))}
          </div>
        ) : (
          <EmptyState
            title="No tasks yet"
            description="Tasks created inside your projects will appear here."
          />
        )}
      </section>
    </div>
  );
}
