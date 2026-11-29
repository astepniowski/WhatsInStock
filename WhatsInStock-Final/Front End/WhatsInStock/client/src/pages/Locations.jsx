
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";

import { locationsApi } from "../api/api";
import { useAuth } from "../auth/AuthContext";

const EMPTY_FORM = {
  name: "",
  building: "",
  floor: "",
  description: "",
};

export default function Locations() {
  const { user } = useAuth();
  const canManageLocations = ["manager", "admin"].includes(user?.role);

  const [locations, setLocations] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [showModal, setShowModal] = useState(false);
  const [editingLocation, setEditingLocation] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const controller = new AbortController();

    async function loadLocations() {
      try {
        const response = await locationsApi.list(
          controller.signal
        );

        if (!controller.signal.aborted) {
          setLocations(response);
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(
            err.message || "Unable to load locations."
          );
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadLocations();

    return () => controller.abort();
  }, []);

  const filteredLocations = useMemo(() => {
    const term = search.trim().toLowerCase();

    if (!term) return locations;

    return locations.filter((location) =>
      [
        location.name,
        location.building,
        location.floor,
        location.description,
      ].some((value) =>
        String(value ?? "").toLowerCase().includes(term)
      )
    );
  }, [locations, search]);

  function openCreateModal() {
    setEditingLocation(null);
    setForm(EMPTY_FORM);
    setError("");
    setSuccess("");
    setShowModal(true);
  }

  function openEditModal(location) {
    setEditingLocation(location);

    setForm({
      name: location.name ?? "",
      building: location.building ?? "",
      floor: location.floor ?? "",
      description: location.description ?? "",
    });

    setError("");
    setSuccess("");
    setShowModal(true);
  }

  function closeModal() {
    if (saving) return;

    setShowModal(false);
    setEditingLocation(null);
    setForm(EMPTY_FORM);
  }

  function handleFormChange(event) {
    const { name, value } = event.target;

    setForm((current) => ({
      ...current,
      [name]: value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();

    if (!canManageLocations) return;

    setSaving(true);
    setError("");
    setSuccess("");

    const locationData = {
      name: form.name.trim(),
      building: form.building.trim(),
      floor: form.floor.trim(),
      description: form.description.trim(),
    };

    try {
      if (editingLocation) {
        const updatedLocation = await locationsApi.update(
          editingLocation.id,
          locationData
        );

        setLocations((current) =>
          current.map((location) =>
            location.id === updatedLocation.id
              ? updatedLocation
              : location
          )
        );

        setSuccess("Location updated successfully.");
      } else {
        const newLocation = await locationsApi.create(
          locationData
        );

        setLocations((current) =>
          [...current, newLocation].sort(
            (a, b) => a.id - b.id
          )
        );

        setSuccess("Location created successfully.");
      }

      setShowModal(false);
      setEditingLocation(null);
      setForm(EMPTY_FORM);
    } catch (err) {
      setError(
        err.message || "Unable to save the location."
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(location) {
    if (!canManageLocations) return;

    const confirmed = window.confirm(
      `Are you sure you want to delete "${location.name}"?`
    );

    if (!confirmed) return;

    setError("");
    setSuccess("");

    try {
      await locationsApi.delete(location.id);

      setLocations((current) =>
        current.filter((item) => item.id !== location.id)
      );

      setSuccess(
        `${location.name} was deleted successfully.`
      );
    } catch (err) {
      setError(
        err.message || "Unable to delete the location."
      );
    }
  }

  return (
    <>
      <section className="page-header">
        <h1>Storage Locations</h1>
        <p>
          View the storage locations configured for your inventory.
        </p>
      </section>

      <section className="card">
        <div className="inventory-toolbar">
          <input
            className="inventory-search"
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search by name, building, or floor..."
            aria-label="Search locations"
          />

          {canManageLocations && (
            <button
              type="button"
              className="primary-button"
              onClick={openCreateModal}
            >
              + Add Location
            </button>
          )}

          <span className="inventory-count">
            {filteredLocations.length} of {locations.length} locations
          </span>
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

        {loading ? (
          <p>Loading locations...</p>
        ) : (
          <div className="table-container">
            <table className="inventory-table">
              <thead>
                <tr>
                  <th>Location Name</th>
                  <th>Building</th>
                  <th>Floor</th>
                  <th>Inventory</th>
                  {canManageLocations && <th>Actions</th>}
                </tr>
              </thead>

              <tbody>
                {filteredLocations.map((location) => (
                  <tr key={location.id}>
                    <td>{location.name}</td>
                    <td>{location.building}</td>
                    <td>{location.floor}</td>

                    <td>
                      <Link
                        to={`/items?location_id=${location.id}`}
                      >
                        View Inventory
                      </Link>
                    </td>

                    {canManageLocations && (
                      <td>
                        <div className="table-actions">
                          <button
                            type="button"
                            className="edit-button"
                            onClick={() =>
                              openEditModal(location)
                            }
                          >
                            Edit
                          </button>

                          <button
                            type="button"
                            className="delete-button"
                            onClick={() =>
                              handleDelete(location)
                            }
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}

                {filteredLocations.length === 0 && (
                  <tr>
                    <td colSpan={canManageLocations? 5 : 4}>
                      {locations.length === 0
                        ? "No storage locations are configured."
                        : "No locations match your search."}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {showModal && canManageLocations && (
        <div
          className="modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              closeModal();
            }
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
                {editingLocation
                  ? "Edit Location"
                  : "Add Location"}
              </h2>

              <button
                type="button"
                className="close-button"
                onClick={closeModal}
                disabled={saving}
                aria-label="Close"
              >
                ×
              </button>
            </div>

            <form onSubmit={handleSubmit}>
              <label htmlFor="location-name">
                Location Name
              </label>
              <input
                id="location-name"
                name="name"
                type="text"
                value={form.name}
                onChange={handleFormChange}
                maxLength={100}
                required
                disabled={saving}
                placeholder="Example: Main Warehouse"
              />

              <label htmlFor="location-building">
                Building
              </label>
              <input
                id="location-building"
                name="building"
                type="text"
                value={form.building}
                onChange={handleFormChange}
                maxLength={100}
                required
                disabled={saving}
                placeholder="Example: Building A"
              />

              <label htmlFor="location-floor">
                Floor
              </label>
              <input
                id="location-floor"
                name="floor"
                type="text"
                value={form.floor}
                onChange={handleFormChange}
                maxLength={30}
                required
                disabled={saving}
                placeholder="Example: 1"
              />

              <label htmlFor="location-description">
                Description
              </label>
              <textarea
                id="location-description"
                name="description"
                value={form.description}
                onChange={handleFormChange}
                maxLength={500}
                rows={3}
                disabled={saving}
                placeholder="Optional details about this location"
              />

              {error && (
                <div className="form-error" role="alert">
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
                    : editingLocation
                      ? "Save Changes"
                      : "Create Location"}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </>
  );
}
