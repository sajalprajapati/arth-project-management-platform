const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

export function validateRegistration({ name, email, password, confirmPassword }) {
  const errors = {};

  if (!name.trim()) errors.name = "Name is required.";
  else if (name.trim().length < 2) errors.name = "Name must be at least 2 characters long.";

  if (!email.trim()) errors.email = "Email is required.";
  else if (!EMAIL_PATTERN.test(email.trim())) errors.email = "Enter a valid email address.";

  if (!password) errors.password = "Password is required.";
  else if (password.length < 8) errors.password = "Password must be at least 8 characters long.";
  else if (!/[A-Za-z]/.test(password) || !/\d/.test(password))
    errors.password = "Password must include at least one letter and one number.";

  if (!confirmPassword) errors.confirmPassword = "Confirm your password.";
  else if (password !== confirmPassword) errors.confirmPassword = "Passwords do not match.";

  return errors;
}

export function validateLogin({ email, password }) {
  const errors = {};
  if (!email.trim()) errors.email = "Email is required.";
  else if (!EMAIL_PATTERN.test(email.trim())) errors.email = "Enter a valid email address.";
  if (!password) errors.password = "Password is required.";
  return errors;
}

export function validateProject({ name }) {
  const errors = {};
  if (!name.trim()) errors.name = "Project name is required.";
  else if (name.trim().length < 3) errors.name = "Project name must be at least 3 characters long.";
  return errors;
}

export function validateTask({ title, dueDate }) {
  const errors = {};
  if (!title.trim()) errors.title = "Task title is required.";
  else if (title.trim().length < 3) errors.title = "Task title must be at least 3 characters long.";
  if (dueDate && Number.isNaN(new Date(dueDate).getTime())) errors.dueDate = "Enter a valid date.";
  return errors;
}

export function validateMember({ email }) {
  const errors = {};
  if (!email.trim()) errors.email = "Email is required.";
  else if (!EMAIL_PATTERN.test(email.trim())) errors.email = "Enter a valid email address.";
  return errors;
}
