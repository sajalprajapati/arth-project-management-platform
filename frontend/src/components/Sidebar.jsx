import { NavLink } from "react-router-dom";

const LINKS = [
  { to: "/dashboard", label: "Dashboard" },
  { to: "/projects", label: "Projects" },
  { to: "/my-tasks", label: "My Tasks" },
];

export default function Sidebar({ open, onNavigate }) {
  return (
    <aside className={open ? "sidebar sidebar-open" : "sidebar"}>
      <nav>
        <ul>
          {LINKS.map((link) => (
            <li key={link.to}>
              <NavLink
                to={link.to}
                onClick={onNavigate}
                className={({ isActive }) => (isActive ? "nav-link nav-link-active" : "nav-link")}
              >
                {link.label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <div className="sidebar-footer">
        <a href="/docs" target="_blank" rel="noreferrer">
          API documentation
        </a>
      </div>
    </aside>
  );
}
