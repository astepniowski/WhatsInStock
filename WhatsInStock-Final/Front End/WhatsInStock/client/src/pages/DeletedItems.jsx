import { Fragment, useCallback, useEffect, useMemo, useState } from "react";

import { itemsApi, locationsApi } from "../api/api";

export default function DeletedItems() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [restoringId, setRestoringId] = useState(null);
  const [expandedHistoryId, setExpandedHistoryId] = useState(null);
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const locationNames = useMemo(
    () =>
      new Map(
        locations.map((location) => [
          Number(location.id),
          location.name,
        ])
      ),
    [locations]
  );

  const loadDeletedItems = useCallback(async (signal) => {
    const response = await itemsApi.deleted(
      { limit: 200, offset: 0 },
      signal
    );

    setItems(response.items);
    setTotal(response.total);
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    async function loadPage() {
      setLoading(true);
      setError("");

      try {
        const [locationResponse] = await Promise.all([
          locationsApi.list(controller.signal),
          loadDeletedItems(controller.signal),
        ]);

        if (!controller.signal.aborted) {
          setLocations(locationResponse);
        }
      } catch (err) {
        if (!controller.signal.aborted && err.code !== "ERR_CANCELED") {
          setError(err.message || "Unable to load deleted items.");
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadPage();

    return () => controller.abort();
  }, [loadDeletedItems]);

  async function handleViewHistory(item) {
    if (expandedHistoryId === item.id) {
      setExpandedHistoryId(null);
      setHistory([]);
      setHistoryError("");
      return;
    }

    setExpandedHistoryId(item.id);
    setHistory([]);
    setHistoryError("");
    setHistoryLoading(true);

    try {
      const response = await itemsApi.history(item.id, {
        limit: 100,
        offset: 0,
      });

      setHistory(response);
    } catch (err) {
      setHistoryError(
        err.message || "Unable to load stock history."
      );
    } finally {
      setHistoryLoading(false);
    }
  }

  async function handleRestore(item) {
    const confirmed = window.confirm(
      `Restore "${item.name}" (SKU: ${item.sku}) to active inventory?`
    );

    if (!confirmed) return;

    setRestoringId(item.id);
    setError("");
    setSuccess("");

    try {
      await itemsApi.restore(item.id);

      if (expandedHistoryId === item.id) {
        setExpandedHistoryId(null);
        setHistory([]);
      }

      setSuccess(`${item.name} was successfully restored.`);
      await loadDeletedItems();
    } catch (err) {
      setError(err.message || "Unable to restore inventory item.");
    } finally {
      setRestoringId(null);
    }
  }

  function formatDate(value) {
    if (!value) return "—";

    const date = new Date(value);

    return Number.isNaN(date.getTime())
      ? value
      : date.toLocaleString();
  }

  return (
    <>
      <section className="page-header">
        <h1>Deleted Items</h1>
        <p>
          Review deleted inventory records, view their stock history,
          and restore items when needed.
        </p>
      </section>

      <section className="card inventory-panel">
        <div className="inventory-count">
          {total} deleted {total === 1 ? "item" : "items"}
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
          <p>Loading deleted items...</p>
        ) : (
          <div className="table-container">
            <table className="inventory-table">
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Item Name</th>
                  <th>Quantity</th>
                  <th>Location</th>
                  <th>Deleted Date</th>
                  <th>Deleted By</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {items.map((item) => (
                    <Fragment key={item.id}>
                    <tr key={item.id}>
                      <td>{item.sku}</td>
                      <td>{item.name}</td>
                      <td>{item.quantity}</td>
                      <td>
                        {locationNames.get(Number(item.location_id)) ||
                          `Location ${item.location_id}`}
                      </td>
                      <td>{formatDate(item.deleted_at)}</td>
                      <td>{item.deleted_by || "—"}</td>
                      <td>
                        <div className="modal-actions">
                          <button
                            type="button"
                            className="secondary-button"
                            disabled={
                              restoringId !== null ||
                              historyLoading
                            }
                            onClick={() => handleViewHistory(item)}
                          >
                            {expandedHistoryId === item.id
                              ? "Hide History"
                              : "View History"}
                          </button>

                          <button
                            type="button"
                            className="secondary-button"
                            disabled={restoringId !== null}
                            onClick={() => handleRestore(item)}
                          >
                            {restoringId === item.id
                              ? "Restoring..."
                              : "Restore"}
                          </button>
                        </div>
                      </td>
                    </tr>

                    {expandedHistoryId === item.id && (
                      <tr key={`${item.id}-history`}>
                        <td colSpan="7">
                          <section className="card">
                            <h3>
                              Stock History — {item.name} ({item.sku})
                            </h3>

                            {historyLoading ? (
                              <p>Loading stock history...</p>
                            ) : historyError ? (
                              <div
                                className="error-message"
                                role="alert"
                              >
                                {historyError}
                              </div>
                            ) : history.length === 0 ? (
                              <p>
                                No stock adjustments were recorded
                                for this item.
                              </p>
                            ) : (
                              <div className="table-container">
                                <table className="inventory-table">
                                  <thead>
                                    <tr>
                                      <th>Date</th>
                                      <th>Previous Quantity</th>
                                      <th>Change</th>
                                      <th>New Quantity</th>
                                      <th>Reason</th>
                                      <th>Username</th>
                                      <th>Note</th>
                                    </tr>
                                  </thead>

                                  <tbody>
                                    {history.map((record) => (
                                      <tr key={record.id}>
                                        <td>
                                          {formatDate(record.created_at)}
                                        </td>
                                        <td>
                                          {record.previous_quantity}
                                        </td>
                                        <td>
                                          {record.delta > 0
                                            ? `+${record.delta}`
                                            : record.delta}
                                        </td>
                                        <td>
                                          {record.quantity_after}
                                        </td>
                                        <td>{record.reason}</td>
                                        <td>{record.username || "Unknown"}</td>
                                        <td>{record.note || "—"}</td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              </div>
                            )}
                          </section>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                ))}

                {items.length === 0 && (
                  <tr>
                    <td colSpan="7">
                      No deleted inventory items found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
