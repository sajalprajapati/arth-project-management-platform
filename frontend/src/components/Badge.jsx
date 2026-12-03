const SLUGS = {
  Todo: "todo",
  "In Progress": "in-progress",
  Completed: "completed",
  Low: "low",
  Medium: "medium",
  High: "high",
};

export default function Badge({ value, kind = "status" }) {
  if (!value) return null;
  return <span className={`badge badge-${kind}-${SLUGS[value] || "default"}`}>{value}</span>;
}
