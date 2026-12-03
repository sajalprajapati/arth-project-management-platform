import { useMemo, useState } from "react";

import EmptyState from "../components/EmptyState";
import ErrorState from "../components/ErrorState";
import Loader from "../components/Loader";
import Modal from "../components/Modal";
import ProjectCard from "../components/ProjectCard";
import ProjectForm from "../components/ProjectForm";
import { useAsync } from "../hooks/useAsync";
import { useToast } from "../hooks/useToast";
import { extractErrorMessage } from "../services/api";
import { createProject, listProjects } from "../services/projectsApi";

export default function ProjectsPage() {
  const { notifySuccess, notifyError } = useToast();
  const { data, loading, error, reload } = useAsync(listProjects, []);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");

  const projects = data || [];

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return projects;
    return projects.filter(
      (project) =>
        project.name.toLowerCase().includes(term) ||
        (project.description || "").toLowerCase().includes(term),
    );
  }, [projects, search]);

  async function handleCreate(payload) {
    try {
      const project = await createProject(payload);
      notifySuccess(`Project "${project.name}" created.`);
      setShowForm(false);
      await reload();
    } catch (requestError) {
      notifyError(extractErrorMessage(requestError, "The project could not be created."));
    }
  }

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Projects</h1>
          <p className="muted">You can only see projects you are a member of.</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => setShowForm(true)}>
          New project
        </button>
      </header>

      <div className="filters">
        <div className="filters-search">
          <label className="sr-only" htmlFor="project-search">
            Search projects
          </label>
          <input
            id="project-search"
            type="search"
            placeholder="Search your projects"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
      </div>

      {loading ? <Loader label="Loading projects…" /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}

      {!loading && !error && projects.length === 0 ? (
        <EmptyState
          title="No projects yet"
          description="Create a project to start planning work with your team."
          action={
            <button type="button" className="btn btn-primary" onClick={() => setShowForm(true)}>
              Create a project
            </button>
          }
        />
      ) : null}

      {!loading && !error && projects.length > 0 && filtered.length === 0 ? (
        <EmptyState
          title="No projects match your search"
          description="Try a different keyword or clear the search box."
        />
      ) : null}

      {filtered.length > 0 ? (
        <div className="card-grid">
          {filtered.map((project) => (
            <ProjectCard key={project.id} project={project} />
          ))}
        </div>
      ) : null}

      {showForm ? (
        <Modal title="Create a project" onClose={() => setShowForm(false)}>
          <ProjectForm
            onSubmit={handleCreate}
            onCancel={() => setShowForm(false)}
            submitLabel="Create project"
          />
        </Modal>
      ) : null}
    </div>
  );
}
