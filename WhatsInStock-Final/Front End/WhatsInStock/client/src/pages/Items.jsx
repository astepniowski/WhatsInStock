import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { itemsApi, locationsApi } from "../api/api";
import { useAuth } from "../auth/AuthContext";

const PAGE_SIZES = [25, 50, 100];

export default function Items() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { user } = useAuth();

  const search = searchParams.get("search") || "";
  const locationId = searchParams.get("location_id") || "";
  const belowReorder = searchParams.get("below_reorder") === "true";
  const limit = Number(searchParams.get("limit")) || 25;
  const offset = Number(searchParams.get("offset")) || 0;

  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const canManage = ["manager", "admin"].includes(user?.role);

  const locationNames = useMemo(
    () => new Map(locations.map((location) => [
      Number(location.id),
      location.name,
    ])),
    [locations]
  );

  useEffect(() => {
    const controller = new AbortController();

    async function loadLocations() {
      try {
        const response = await locationsApi.list(controller.signal);
        setLocations(response);
      } catch (err) {
        if (err.code !== "ERR_CANCELED") {
          setError(err.message || "Unable to load locations.");
        }
      }
    }

    loadLocations();

    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    async function loadItems() {
      setLoading(true);
      setError("");

      const params = {
        search: search || undefined,
        location_id: locationId || undefined,
        below_reorder: belowReorder || undefined,
        limit: PAGE_SIZES.includes(limit) ? limit : 25,
        offset,
      };

      try {
        const response = await itemsApi.list(params, controller.signal);

        setItems(response.items);
        setTotal(response.total);
      } catch (err) {
        if (err.code !== "ERR_CANCELED") {
          setError(err.message || "Unable to load inventory.");
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadItems();

    return () => controller.abort();
  }, [search, locationId, belowReorder, limit, offset]);

  function updateFilters(changes) {
    const next = new URLSearchParams(searchParams);

    Object.entries(changes).forEach(([key, value]) => {
      if (value === "" || value === false || value == null) {
        next.delete(key);
      } else {
        next.set(key, String(value));
      }
    });

    next.set("offset", "0");
    setSearchParams(next);
  }

  function changePage(nextOffset) {
    const next = new URLSearchParams(searchParams);
    next.set("offset", String(nextOffset));
    setSearchParams(next);
  }

  const currentPage = Math.floor(offset / limit) + 1;
  const totalPages = Math.max(1, Math.ceil(total / limit));
  const firstItem = total === 0 ? 0 : offset + 1;
  const lastItem = Math.min(offset + limit, total);

  return (
    <>
      <section className="page-header">
        <h1>Inventory Management</h1>
        <p>Search, track, and manage your inventory items.</p>
      </section>

      <section className="card inventory-panel">
        <div className="inventory-toolbar">
          <input
            className="inventory-search"
            type="search"
            placeholder="Search by SKU or item name..."
            value={search}
            onChange={(event) => updateFilters({
              search: event.target.value,
            })}
          />

          <select
            className="inventory-filter"
            value={locationId}
            onChange={(event) => updateFilters({
              location_id: event.target.value,
            })}
            aria-label="Filter by location"
          >
            <option value="">All Locations</option>
            {locations.map((location) => (
              <option key={location.id} value={location.id}>
                {location.name}
              </option>
            ))}
          </select>

          <label>
            <input
              type="checkbox"
              checked={belowReorder}
              onChange={(event) => updateFilters({
                below_reorder: event.target.checked,
              })}
            />
            Low stock only
          </label>

          {canManage && (
            <Link className="primary-button" to="/items/new">
              + Add Item
            </Link>
          )}
        </div>

        {error && (
          <div className="error-message" role="alert">
            {error}
          </div>
        )}

        <div className="inventory-count">
          Showing {firstItem}-{lastItem} of {total} items
        </div>

        {loading ? (
          <p>Loading inventory...</p>
        ) : (
          <div className="table-container">
            <table className="inventory-table">
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Item Name</th>
                  <th>Quantity</th>
                  <th>Reorder Point</th>
                  <th>Location</th>
                  <th>Last Updated</th>
                  <th>Created</th>
                </tr>
              </thead>

              <tbody>
                {items.map((item) => {
                  const isLowStock =
                    item.quantity <= item.reorder_point;

                  return (
                    <tr key={item.id}>
                      <td>
                        <Link to={`/items/${item.id}`}>
                          {item.sku}
                        </Link>
                      </td>
                      <td>{item.name}</td>
                      <td className={isLowStock ? "low-stock-value" : ""}>
                        {item.quantity}
                        {isLowStock && (
                          <span className="low-stock-pill">
                            Low Stock
                          </span>
                        )}
                      </td>
                      <td>{item.reorder_point}</td>
                      <td>
                        {locationNames.get(Number(item.location_id)) ||
                          `Location ${item.location_id}`}
                      </td>
                      <td>
                        {item.updated_at
                          ? new Date(item.updated_at).toLocaleString()
                          : "—"}
                      </td>
                      <td>
                        {item.created_at
                          ? new Date(item.created_at).toLocaleDateString()
                          : "—"}
                      </td>
                    </tr>
                  );
                })}

                {items.length === 0 && (
                  <tr>
                    <td colSpan="7">
                      No matching inventory items found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}

        <div className="pagination-controls">
          <label>
            Items per page
            <select
              value={PAGE_SIZES.includes(limit) ? limit : 25}
              onChange={(event) => updateFilters({
                limit: event.target.value,
              })}
            >
              {PAGE_SIZES.map((size) => (
                <option key={size} value={size}>
                  {size}
                </option>
              ))}
            </select>
          </label>

          <div className="pagination-buttons">
            <button
              type="button"
              className="secondary-button"
              disabled={offset === 0 || loading}
              onClick={() => changePage(Math.max(0, offset - limit))}
            >
              Previous
            </button>

            <span>
              Page {currentPage} of {totalPages}
            </span>

            <button
              type="button"
              className="secondary-button"
              disabled={offset + limit >= total || loading}
              onClick={() => changePage(offset + limit)}
            >
              Next
            </button>
          </div>
        </div>
      </section>
    </>
  );
}
