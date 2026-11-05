
import { useEffect, useMemo, useState } from "react";

const API = "/api/v1";

const emptyForm = {
  location_id: "",
  location_name: "",
  building: "",
  floor: "",
  description: "",
};

export default function Locations() {
  const [locations, setLocations] = useState([]);
  const [inventory, setInventory] = useState([]);
  const [search, setSearch] = useState("");
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  async function request(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(localStorage.getItem("whatsinstock_access_token") ? { Authorization: `Bearer ${localStorage.getItem("whatsinstock_access_token")}` } : {}),
        ...options.headers,
      },
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(data.error || "The request failed.");
    }

    return data;
  }

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const [locationData, inventoryData] = await Promise.all([
        request(`${API}/locations`),
        request(`${API}/items`),
      ]);

      setLocations(locationData.map((location) => ({ ...location, location_name: location.location_name ?? location.name ?? "" })));
      setInventory(Array.isArray(inventoryData.items) ? inventoryData.items : []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const filteredLocations = useMemo(() => {
    const term = search.toLowerCase().trim();

    return locations.filter((location) =>
      [
        location.location_id,
        location.location_name,
        location.building,
        location.floor,
        location.description,
      ].some((value) =>
        String(value ?? "").toLowerCase().includes(term)
      )
    );
  }, [locations, search]);

  function getStats(location) {
    const items = inventory.filter(
      (item) => item.location === location.location_name
    );

    return {
      itemCount: items.length,
      units: items.reduce(
        (total, item) => total + Number(item.current_stock || 0),
        0
      ),
    };
  }

  function openAdd() {
    setForm(emptyForm);
    setEditingId(null);
    setError("");
    setSuccess("");
    setModalOpen(true);
  }

  function openEdit(location) {
    setForm({
      location_id: location.location_id ?? "",
      location_name: location.location_name ?? "",
      building: location.building ?? "",
      floor: location.floor ?? "",
      description: location.description ?? "",
    });

    setEditingId(location.id);
    setError("");
    setSuccess("");
    setModalOpen(true);
  }

  function closeModal() {
    setModalOpen(false);
    setEditingId(null);
    setForm(emptyForm);
    setError("");
  }

  function updateField(event) {
    const { name, value } = event.target;

    setForm((current) => ({
      ...current,
      [name]: value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");

    try {
      const url = editingId
        ? `${API}/locations/${editingId}`
        : `${API}/locations`;

      await request(url, {
        method: editingId ? "PUT" : "POST",
        body: JSON.stringify(form),
      });

      closeModal();
      setSuccess(
        editingId
          ? "Location updated successfully."
          : "Location added successfully."
      );

      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(location) {
    const stats = getStats(location);

    if (stats.itemCount > 0) {
      setError(
        `Cannot delete "${location.location_name}" because it has ${stats.itemCount} inventory item(s). Reassign those items first.`
      );
      return;
    }

    if (
      !window.confirm(
        `Delete location "${location.location_name}"? This cannot be undone.`
      )
    ) {
      return;
    }

    setError("");
    setSuccess("");

    try {
      await request(`${API}/locations/${location.id}`, {
        method: "DELETE",
      });

      setSuccess("Location deleted successfully.");
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main className="page-content">
      <section className="page-heading">
        <h1>Location Management</h1>
        <p>Manage the locations where inventory is stored.</p>
      </section>

      {error && (
        <div className="notice error" role="alert">
          {error}
          <button
            type="button"
            onClick={() => setError("")}
            aria-label="Dismiss error"
          >
            ×
          </button>
        </div>
      )}

      {success && (
        <div className="notice success" role="status">
          {success}
          <button
            type="button"
            onClick={() => setSuccess("")}
            aria-label="Dismiss message"
          >
            ×
          </button>
        </div>
      )}

      <section className="panel">
        <div className="toolbar">
          <input
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search locations..."
            aria-label="Search locations"
          />

          <button className="primary-button" onClick={openAdd}>
            + Add Location
          </button>
        </div>

        {loading ? (
          <p>Loading locations...</p>
        ) : (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Location ID</th>
                  <th>Location Name</th>
                  <th>Building</th>
                  <th>Floor</th>
                  <th>Inventory Items</th>
                  <th>Total Units</th>
                  <th>Description</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {filteredLocations.map((location) => {
                  const stats = getStats(location);

                  return (
                    <tr key={location.id}>
                      <td>{location.location_id}</td>
                      <td>{location.location_name}</td>
                      <td>{location.building}</td>
                      <td>{location.floor}</td>
                      <td>{stats.itemCount}</td>
                      <td>{stats.units}</td>
                      <td>{location.description || "—"}</td>
                      <td>
                        <div className="action-buttons">
                          <button
                            className="edit-button"
                            onClick={() => openEdit(location)}
                          >
                            Edit
                          </button>

                          <button
                            className="delete-button"
                            onClick={() => handleDelete(location)}
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}

                {filteredLocations.length === 0 && (
                  <tr>
                    <td colSpan="8">
                      {locations.length === 0
                        ? "No locations found. Add your first location."
                        : "No locations match your search."}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {modalOpen && (
        <div
          className="modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeModal();
          }}
        >
          <section
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="location-modal-title"
          >
            <div className="modal-header">
              <h2 id="location-modal-title">
                {editingId ? "Edit Location" : "Add Location"}
              </h2>

              <button
                type="button"
                className="close-button"
                onClick={closeModal}
                aria-label="Close dialog"
              >
                ×
              </button>
            </div>

            <form onSubmit={handleSubmit}>
              <label>
                Location ID
                <input
                  name="location_id"
                  value={form.location_id}
                  onChange={updateField}
                  placeholder="LOC-002"
                  required
                />
              </label>

              <label>
                Location Name
                <input
                  name="location_name"
                  value={form.location_name}
                  onChange={updateField}
                  placeholder="Warehouse B"
                  required
                />
              </label>

              <label>
                Building
                <input
                  name="building"
                  value={form.building}
                  onChange={updateField}
                  placeholder="Main Warehouse"
                  required
                />
              </label>

              <label>
                Floor
                <input
                  name="floor"
                  value={form.floor}
                  onChange={updateField}
                  placeholder="1"
                  required
                />
              </label>

              <label>
                Description
                <textarea
                  name="description"
                  value={form.description}
                  onChange={updateField}
                  placeholder="Describe this storage location"
                  rows="3"
                />
              </label>

              {error && (
                <p className="form-error" role="alert">
                  {error}
                </p>
              )}

              <div className="modal-actions">
                <button
                  type="submit"
                  className="primary-button"
                  disabled={saving}
                >
                  {saving
                    ? "Saving..."
                    : editingId
                      ? "Save Location"
                      : "Add Location"}
                </button>

                <button
                  type="button"
                  className="secondary-button"
                  onClick={closeModal}
                  disabled={saving}
                >
                  Cancel
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </main>
  );
}




