import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return (
    <div className="page">
      <div className="state-card">
        <h3>Page not found</h3>
        <p>The page you were looking for does not exist.</p>
        <Link className="btn btn-primary" to="/dashboard">
          Back to dashboard
        </Link>
      </div>
    </div>
  );
}
