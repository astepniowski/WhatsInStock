import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";

import { itemsApi, locationsApi } from "../api/api";
import { useAuth } from "../auth/AuthContext";

const ADJUSTMENT_REASONS = [
  { value: "received", label: "Received" },
  { value: "sale", label: "Sale" },
  { value: "damaged", label: "Damaged" },
  { value: "count_correction", label: "Count Correction" },
  { value: "transfer", label: "Transfer" },
];

export default function ItemDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { user } = useAuth();

  const [item, setItem] = useState(null);
  const [history, setHistory] = useState([]);
  const [locations, setLocations] = useState([]);
  const [historyOffset, setHistoryOffset] = useState(0);
  const [hasMoreHistory, setHasMoreHistory] = useState(false);
  const [loading, setLoading] = useState(true);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(location.state?.success || "");

  const [delta, setDelta] = useState("");
  const [reason, setReason] = useState("received");
  const [note, setNote] = useState("");
  const [adjusting, setAdjusting] = useState(false);
  const [adjustmentError, setAdjustmentError] = useState("");

  const canManage = ["manager", "admin"].includes(user?.role);

  const loadHistory = useCallback(async (offset, signal) => {
    const response = await itemsApi.history(
      id,
      { limit: 20, offset },
      signal
    );

    setHistory((previous) =>
      offset === 0 ? response : [...previous, ...response]
    );

    setHistoryOffset(offset + response.length);
    setHasMoreHistory(response.length === 20);
  }, [id]);

  const loadDetails = useCallback(async (signal) => {
    const [itemResponse, historyResponse, locationResponse] =
      await Promise.all([
        itemsApi.get(id, signal),
        itemsApi.history(id, { limit: 20, offset: 0 }, signal),
        locationsApi.list(signal),
      ]);

    if (signal?.aborted) return;

    setItem(itemResponse);
    setHistory(historyResponse);
    setHistoryOffset(historyResponse.length);
    setHasMoreHistory(historyResponse.length === 20);
    setLocations(locationResponse);
  }, [id]);

  useEffect(() => {
    const controller = new AbortController();

    async function initialize() {
      setLoading(true);
      setError("");

      try {
        await loadDetails(controller.signal);
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err.message || "Unable to load item details.");
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    initialize();

    return () => controller.abort();
  }, [loadDetails]);

  async function submitAdjustment(event) {
    event.preventDefault();
    setAdjustmentError("");
    setSuccess("");

    const amount = Number(delta);

    if (!Number.isInteger(amount) || amount === 0) {
      setAdjustmentError(
        "Enter a non-zero whole number for the stock adjustment."
      );
      return;
    }

    setAdjusting(true);

    try {
      const updatedItem = await itemsApi.adjust(id, {
        delta: amount,
        reason,
        note: note.trim() || null,
      });

      setItem(updatedItem);
      setDelta("");
      setNote("");
      setSuccess("Stock adjustment recorded successfully.");

      await loadHistory(0);
    } catch (err) {
      setAdjustmentError(
        err.status === 400
          ? err.message
          : err.message || "Unable to adjust stock."
      );
    } finally {
      setAdjusting(false);
    }
  }

  async function loadMoreHistory() {
    setHistoryLoading(true);

    try {
      await loadHistory(historyOffset);
    } catch (err) {
      setError(err.message || "Unable to load additional history.");
    } finally {
      setHistoryLoading(false);
    }
  }

  async function deleteItem() {
    if (!window.confirm(
      `Are you sure you want to delete "${item.name}" (${item.sku})?`
    )) {
      return;
    }

    setError("");

    try {
      await itemsApi.delete(id);
      navigate("/items", {
        replace: true,
        state: { success: "Inventory item deleted successfully." },
      });
    } catch (err) {
      setError(err.message || "Unable to delete inventory item.");
    }
  }

  if (loading) {
    return (
      <section className="card">
        <p>Loading item details...</p>
      </section>
    );
  }

  if (error && !item) {
    return (
      <section className="card">
        <div className="error-message" role="alert">{error}</div>
        <Link to="/items">Back to Inventory</Link>
      </section>
    );
  }

  if (!item) {
    return null;
  }

  const locationName =
    locations.find(
      (entry) => Number(entry.id) === Number(item.location_id)
    )?.name || `Location ${item.location_id}`;

  const isLowStock = item.quantity <= item.reorder_point;

  return (
    <>
      <section className="page-header">
        <h1>{item.name}</h1>
        <p>SKU: {item.sku}</p>
      </section>

      <p>
        <Link to="/items">← Back to Inventory</Link>
      </p>

      {success && (
        <div className="success-message" role="status">
          {success}
        </div>
      )}

      {error && (
        <div className="error-message" role="alert">
          {error}
        </div>
      )}

      <section className="content-grid">
        <article className="card">
          <h2>Item Information</h2>

          <dl className="item-details-list">
            <dt>SKU</dt>
            <dd>{item.sku}</dd>

            <dt>Item Name</dt>
            <dd>{item.name}</dd>

            <dt>Current Quantity</dt>
            <dd>
              <strong className={isLowStock ? "low-stock-value" : ""}>
                {item.quantity}
              </strong>
              {isLowStock && (
                <span className="low-stock-pill">Low Stock</span>
              )}
            </dd>

            <dt>Reorder Point</dt>
            <dd>{item.reorder_point}</dd>

            <dt>Location</dt>
            <dd>{locationName}</dd>

            <dt>Created</dt>
            <dd>{new Date(item.created_at).toLocaleString()}</dd>

            <dt>Last Updated</dt>
            <dd>{new Date(item.updated_at).toLocaleString()}</dd>
          </dl>

          {canManage && (
            <div className="table-actions">
              <Link
                className="edit-button"
                to={`/items/${item.id}/edit`}
              >
                Edit Item
              </Link>

              <button
                type="button"
                className="delete-button"
                onClick={deleteItem}
              >
                Delete Item
              </button>
            </div>
          )}
        </article>

        <article className="card">
          <h2>Adjust Stock</h2>
          <p>
            Record a stock change. Every adjustment is added to the
            item's history.
          </p>

          {adjustmentError && (
            <div className="error-message" role="alert">
              {adjustmentError}
            </div>
          )}

          <form onSubmit={submitAdjustment}>
            <label>
              Quantity Change
              <input
                type="number"
                step="1"
                value={delta}
                onChange={(event) => setDelta(event.target.value)}
                placeholder="Example: 10 or -3"
                required
              />
            </label>

            <label>
              Reason
              <select
                value={reason}
                onChange={(event) => setReason(event.target.value)}
                required
              >
                {ADJUSTMENT_REASONS.map((entry) => (
                  <option key={entry.value} value={entry.value}>
                    {entry.label}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Note (Optional)
              <textarea
                value={note}
                onChange={(event) => setNote(event.target.value)}
                rows="3"
              />
            </label>

            <button
              type="submit"
              className="primary-button"
              disabled={adjusting}
            >
              {adjusting ? "Recording..." : "Record Adjustment"}
            </button>
          </form>
        </article>
      </section>

      <section className="card report-table-card">
        <h2>Stock History</h2>
        <p>Historical stock adjustments, newest first.</p>

        <div className="table-container">
          <table className="inventory-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Change</th>
                <th>Reason</th>
                <th>Quantity After</th>
                <th>User ID</th>
                <th>Note</th>
              </tr>
            </thead>

            <tbody>
              {history.map((entry) => (
                <tr key={entry.id}>
                  <td>{new Date(entry.created_at).toLocaleString()}</td>
                  <td className={
                    entry.delta < 0 ? "low-stock-value" : ""
                  }>
                    {entry.delta > 0 ? "+" : ""}
                    {entry.delta}
                  </td>
                  <td>{entry.reason}</td>
                  <td>{entry.quantity_after}</td>
                  <td>{entry.user_id ?? "Unknown"}</td>
                  <td>{entry.note || "—"}</td>
                </tr>
              ))}

              {history.length === 0 && (
                <tr>
                  <td colSpan="6">No stock history available.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {hasMoreHistory && (
          <button
            type="button"
            className="secondary-button"
            onClick={loadMoreHistory}
            disabled={historyLoading}
          >
            {historyLoading ? "Loading..." : "Load More History"}
          </button>
        )}
      </section>
    </>
  );
}
