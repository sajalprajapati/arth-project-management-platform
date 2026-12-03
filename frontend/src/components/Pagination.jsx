export default function Pagination({ page, totalPages, total, onChange }) {
  if (!total) return null;

  const canGoBack = page > 1;
  const canGoForward = page < totalPages;

  return (
    <nav className="pagination" aria-label="Task pagination">
      <button
        type="button"
        className="btn btn-secondary btn-small"
        onClick={() => onChange(page - 1)}
        disabled={!canGoBack}
      >
        Previous
      </button>
      <span>
        Page {page} of {Math.max(totalPages, 1)} · {total} task{total === 1 ? "" : "s"}
      </span>
      <button
        type="button"
        className="btn btn-secondary btn-small"
        onClick={() => onChange(page + 1)}
        disabled={!canGoForward}
      >
        Next
      </button>
    </nav>
  );
}
