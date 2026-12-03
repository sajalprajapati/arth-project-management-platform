import { Link } from "react-router-dom";

import { formatDate, initials } from "../utils/format";

export default function ProjectCard({ project }) {
  const completion = project.task_count
    ? Math.round((project.completed_task_count / project.task_count) * 100)
    : 0;

  return (
    <article className="card project-card">
      <header className="project-card-header">
        <div>
          <h3>
            <Link to={`/projects/${project.id}`}>{project.name}</Link>
          </h3>
          <p className="muted">{project.description || "No description provided."}</p>
        </div>
        {project.is_owner ? <span className="badge badge-role-owner">Owner</span> : null}
      </header>

      <dl className="project-card-meta">
        <div>
          <dt>Members</dt>
          <dd>{project.member_count}</dd>
        </div>
        <div>
          <dt>Tasks</dt>
          <dd>{project.task_count}</dd>
        </div>
        <div>
          <dt>Completed</dt>
          <dd>{project.completed_task_count}</dd>
        </div>
        <div>
          <dt>Created</dt>
          <dd>{formatDate(project.created_at)}</dd>
        </div>
      </dl>

      <div className="progress" aria-label={`${completion}% of tasks completed`}>
        <span style={{ width: `${completion}%` }} />
      </div>

      <footer className="project-card-footer">
        <span className="avatar" title={project.owner.name}>
          {initials(project.owner.name)}
        </span>
        <span className="muted">
          {project.owner.name} · {project.owner.email}
        </span>
        <Link className="btn btn-secondary btn-small" to={`/projects/${project.id}`}>
          Open
        </Link>
      </footer>
    </article>
  );
}
