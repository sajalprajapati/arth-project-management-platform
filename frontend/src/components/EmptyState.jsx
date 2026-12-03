export default function EmptyState({ title, description, action }) {
  return (
    <div className="state-card">
      <h3>{title}</h3>
      {description ? <p>{description}</p> : null}
      {action}
    </div>
  );
}
