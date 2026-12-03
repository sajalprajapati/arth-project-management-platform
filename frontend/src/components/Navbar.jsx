import { useAuth } from "../hooks/useAuth";
import { initials } from "../utils/format";

export default function Navbar({ onToggleSidebar }) {
  const { user, signOut } = useAuth();

  return (
    <header className="navbar">
      <div className="navbar-left">
        <button
          type="button"
          className="icon-button navbar-toggle"
          onClick={onToggleSidebar}
          aria-label="Toggle navigation"
        >
          ☰
        </button>
        <span className="brand">ARTH Projects</span>
      </div>

      <div className="navbar-right">
        <div className="navbar-user">
          <span className="avatar" aria-hidden="true">
            {initials(user?.name)}
          </span>
          <span className="navbar-user-details">
            <strong>{user?.name}</strong>
            <small>{user?.email}</small>
          </span>
        </div>
        <button type="button" className="btn btn-secondary btn-small" onClick={signOut}>
          Log out
        </button>
      </div>
    </header>
  );
}
