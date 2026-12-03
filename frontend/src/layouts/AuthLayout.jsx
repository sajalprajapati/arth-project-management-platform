import { Outlet } from "react-router-dom";

export default function AuthLayout() {
  return (
    <div className="auth-shell">
      <section className="auth-intro">
        <h1>ARTH Project Management Platform</h1>
        <p>
          Plan projects, assign work and track progress with policy-based access control on every
          action.
        </p>
        <ul>
          <li>JWT authentication with refresh tokens</li>
          <li>Centralized policy engine for authorization</li>
          <li>Projects, members, tasks and dashboard statistics</li>
        </ul>
      </section>
      <section className="auth-panel">
        <Outlet />
      </section>
    </div>
  );
}
