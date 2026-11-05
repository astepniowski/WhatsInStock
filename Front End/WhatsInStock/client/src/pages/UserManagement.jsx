import { useEffect, useMemo, useState } from "react";

const API = "/api/v1";

const EMPTY_FORM = {
  username: "",
  password: "",
  role: "staff",
};

export default function UserManagement() {
  const [users, setUsers] = useState([]);
  const [search, setSearch] = useState("");
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  async function request(path, options = {}) {
    const token = localStorage.getItem("whatsinstock_access_token");

    const response = await fetch(`${API}${path}`, {
      ...options,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.headers,
      },
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(
        data.detail || data.error || `Request failed (${response.status}).`
      );
    }

    return data;
  }

  async function loadUsers() {
    setLoading(true);
    setError("");

    try {
      const data = await request("/users");
      setUsers(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadUsers();
  }, []);

  const filteredUsers = useMemo(() => {
    const term = search.toLowerCase().trim();

    return users.filter((user) =>
      [user.username, user.role, user.is_active ? "active" : "inactive"]
        .some((value) => String(value ?? "").toLowerCase().includes(term))
    );
  }, [users, search]);

  function openAdd() {
    setForm(EMPTY_FORM);
    setEditingId(null);
    setError("");
    setSuccess("");
    setModalOpen(true);
  }

  function openEdit(user) {
    setForm({
      username: user.username,
      password: "",
      role: user.role,
    });
    setEditingId(user.id);
    setError("");
    setSuccess("");
    setModalOpen(true);
  }

  function closeModal() {
    if (saving) return;
    setModalOpen(false);
    setForm(EMPTY_FORM);
    setEditingId(null);
  }

  function updateForm(field, value) {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);

    try {
      if (editingId === null) {
        await request("/users", {
          method: "POST",
          body: JSON.stringify({
            username: form.username.trim(),
            password: form.password,
            role: form.role,
          }),
        });

        setSuccess("User created successfully.");
      } else {
        await request(`/users/${editingId}`, {
          method: "PUT",
          body: JSON.stringify({
            username: form.username.trim(),
            role: form.role,
          }),
        });

        setSuccess("User updated successfully.");
      }

      setModalOpen(false);
      setForm(EMPTY_FORM);
      setEditingId(null);
      await loadUsers();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function toggleStatus(user) {
    const action = user.is_active ? "deactivate" : "activate";

    const confirmed = window.confirm(
      `Are you sure you want to ${action} the account "${user.username}"?`
    );

    if (!confirmed) return;

    setError("");
    setSuccess("");

    try {
      await request(`/users/${user.id}/status`, {
        method: "PATCH",
        body: JSON.stringify({
          is_active: !user.is_active,
        }),
      });

      setSuccess(
        `${user.username} was ${user.is_active ? "deactivated" : "activated"} successfully.`
      );

      await loadUsers();
    } catch (err) {
      setError(err.message);
    }
  }

  const activeCount = users.filter((user) => user.is_active).length;
  const inactiveCount = users.length - activeCount;
  const adminCount = users.filter(
    (user) => user.role === "admin" && user.is_active
  ).length;

  return (
    <section className="user-management-page">
      <div className="page-header">
        <div>
          <h1>User Management</h1>
          <p>Manage user accounts, permissions, and account status.</p>
        </div>

        <button className="primary-button" onClick={openAdd}>
          + Add User
        </button>
      </div>

      {error && (
        <div className="error-message" role="alert">
          {error}
        </div>
      )}

      {success && (
        <div className="success-message" role="status">
          {success}
        </div>
      )}

      <div className="stats-grid">
        <div className="stat-card">
          <h3>Total Users</h3>
          <p>{users.length}</p>
        </div>

        <div className="stat-card">
          <h3>Active Users</h3>
          <p>{activeCount}</p>
        </div>

        <div className="stat-card">
          <h3>Inactive Users</h3>
          <p>{inactiveCount}</p>
        </div>

        <div className="stat-card">
          <h3>Active Administrators</h3>
          <p>{adminCount}</p>
        </div>
      </div>

      <div className="table-card">
        <div className="table-toolbar">
          <h2>Registered Users</h2>

          <input
            type="search"
            placeholder="Search users..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            aria-label="Search users"
          />
        </div>

        {loading ? (
          <p className="loading-message">Loading users...</p>
        ) : (
          <div className="table-responsive">
            <table>
              <thead>
                <tr>
                  <th>Username</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Date Created</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {filteredUsers.length === 0 ? (
                  <tr>
                    <td colSpan="5" className="empty-state">
                      No users found.
                    </td>
                  </tr>
                ) : (
                  filteredUsers.map((user) => (
                    <tr key={user.id}>
                      <td>{user.username}</td>

                      <td>
                        <span className={`role-badge role-${user.role}`}>
                          {user.role}
                        </span>
                      </td>

                      <td>
                        <span
                          className={`status-badge ${
                            user.is_active ? "status-active" : "status-inactive"
                          }`}
                        >
                          {user.is_active ? "Active" : "Inactive"}
                        </span>
                      </td>

                      <td>
                        {user.created_at
                          ? new Date(
                              `${user.created_at.replace(" ", "T")}Z`
                            ).toLocaleDateString()
                          : "—"}
                      </td>

                      <td>
                        <div className="user-actions">
                          <button
                            className="secondary-button"
                            onClick={() => openEdit(user)}
                          >
                            Edit
                          </button>

                          <button
                            className={
                              user.is_active
                                ? "danger-button"
                                : "secondary-button"
                            }
                            onClick={() => toggleStatus(user)}
                          >
                            {user.is_active ? "Deactivate" : "Activate"}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {modalOpen && (
        <div className="modal-backdrop" onClick={closeModal}>
          <section
            className="modal-card"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="modal-header">
              <h2>{editingId === null ? "Add New User" : "Edit User"}</h2>

              <button
                type="button"
                className="modal-close"
                onClick={closeModal}
                disabled={saving}
                aria-label="Close"
              >
                ×
              </button>
            </div>

            <form onSubmit={handleSubmit}>
              <label>
                Username
                <input
                  type="text"
                  value={form.username}
                  onChange={(event) =>
                    updateForm("username", event.target.value)
                  }
                  minLength={3}
                  maxLength={50}
                  required
                />
              </label>

              {editingId === null && (
                <label>
                  Initial Password
                  <input
                    type="password"
                    value={form.password}
                    onChange={(event) =>
                      updateForm("password", event.target.value)
                    }
                    minLength={8}
                    autoComplete="new-password"
                    required
                  />
                </label>
              )}

              <label>
                Account Role
                <select
                  value={form.role}
                  onChange={(event) => updateForm("role", event.target.value)}
                >
                  <option value="staff">Staff</option>
                  <option value="manager">Manager</option>
                  <option value="admin">Admin</option>
                </select>
              </label>

              {error && (
                <div className="error-message" role="alert">
                  {error}
                </div>
                              )}

              <div className="modal-actions">
                <button
                  type="button"
                  className="secondary-button"
                  onClick={closeModal}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="primary-button"
                  disabled={saving}
                >
                  {saving
                    ? "Saving..."
                    : editingId === null
                      ? "Create User"
                      : "Save Changes"}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </section>
  );
}