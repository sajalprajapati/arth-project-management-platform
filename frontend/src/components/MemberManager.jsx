import { useState } from "react";

import FormField from "./FormField";
import { formatDate, initials } from "../utils/format";
import { validateMember } from "../utils/validators";

export default function MemberManager({
  members,
  canManage,
  currentUserId,
  onAdd,
  onRemove,
  busy = false,
}) {
  const [email, setEmail] = useState("");
  const [errors, setErrors] = useState({});

  async function handleSubmit(event) {
    event.preventDefault();
    const validationErrors = validateMember({ email });
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) return;

    const added = await onAdd(email.trim().toLowerCase());
    if (added) setEmail("");
  }

  return (
    <section className="panel">
      <header className="panel-header">
        <h2>Members</h2>
        <span className="muted small">{members.length} total</span>
      </header>

      <ul className="member-list">
        {members.map((member) => (
          <li key={member.user.id}>
            <span className="avatar" aria-hidden="true">
              {initials(member.user.name)}
            </span>
            <div className="member-details">
              <strong>
                {member.user.name}
                {member.user.id === currentUserId ? " (you)" : ""}
              </strong>
              <span className="muted small">{member.user.email}</span>
              <span className="muted small">Joined {formatDate(member.joined_at)}</span>
            </div>
            {member.is_owner ? <span className="badge badge-role-owner">Owner</span> : null}
            {canManage && !member.is_owner ? (
              <button
                type="button"
                className="btn btn-ghost btn-small"
                onClick={() => onRemove(member.user)}
                disabled={busy}
              >
                Remove
              </button>
            ) : null}
          </li>
        ))}
      </ul>

      {canManage ? (
        <form className="form member-form" onSubmit={handleSubmit} noValidate>
          <FormField
            label="Add a registered user by email"
            htmlFor="member-email"
            error={errors.email}
            required
          >
            <input
              id="member-email"
              type="email"
              value={email}
              onChange={(event) => {
                setEmail(event.target.value);
                setErrors({});
              }}
              placeholder="teammate@example.com"
            />
          </FormField>
          <button type="submit" className="btn btn-primary btn-small" disabled={busy}>
            {busy ? "Adding…" : "Add member"}
          </button>
        </form>
      ) : (
        <p className="muted small">Only the project owner can manage members.</p>
      )}
    </section>
  );
}
