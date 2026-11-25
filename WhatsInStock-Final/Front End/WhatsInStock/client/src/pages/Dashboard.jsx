import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { itemsApi, locationsApi, reportsApi } from "../api/api";
import { useAuth } from "../auth/AuthContext";

function StatCards({
  inventoryCount,
  locationCount,
  lowStockCount,
  deletedCount,
  canManage,
}) {
  const stats = [
    ["Total Inventory Items", inventoryCount],
    ["Low Stock Items", lowStockCount],
    ["Locations", locationCount],
  ];

  if (canManage) {
    stats.push(["Deleted Items", deletedCount]);
  }

  return (
    <section className="stats-grid">
      {stats.map(([label, value]) => (
        <article className="card stat-card" key={label}>
          <h3>{label}</h3>
          <div className="stat-value">{value}</div>
        </article>
      ))}
    </section>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const canManage = ["manager", "admin"].includes(user?.role);

  const [inventoryCount, setInventoryCount] = useState(0);
  const [deletedCount, setDeletedCount] = useState(0);
  const [locations, setLocations] = useState([]);
  const [lowStock, setLowStock] = useState([]);
  const [lowStockCount, setLowStockCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    async function loadDashboard() {
      setLoading(true);
      setError("");

      try {
        const requests = [
          itemsApi.list({ limit: 1 }, controller.signal),
          locationsApi.list(controller.signal),
          reportsApi.lowStock(
            { limit: 10, offset: 0 },
            controller.signal
          ),
        ];

        if (canManage) {
          requests.push(
            itemsApi.deleted(
              { limit: 1, offset: 0 },
              controller.signal
            )
          );
        }

        const responses = await Promise.all(requests);

        if (controller.signal.aborted) return;

        const [
          inventoryResponse,
          locationResponse,
          lowStockResponse,
        ] = responses;

        setInventoryCount(inventoryResponse.total);
        setLocations(locationResponse);
        setLowStock(lowStockResponse.items);
        setLowStockCount(lowStockResponse.total);

        if (canManage) {
          setDeletedCount(responses[3].total);
        }
      } catch (err) {
        if (
          err.name !== "CanceledError" &&
          err.code !== "ERR_CANCELED"
        ) {
          setError(err.message || "Unable to load dashboard data.");
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadDashboard();

    return () => controller.abort();
  }, [canManage]);

  return (
    <>
      <section className="page-header">
        <h1>Dashboard</h1>
        <p>
          Welcome to WhatsInStock. Here's an overview of your inventory.
        </p>
      </section>

      {error && (
        <div className="error-message" role="alert">
          {error}
        </div>
      )}

      {loading ? (
        <section className="card">
          <p>Loading dashboard data...</p>
        </section>
      ) : (
        <>
          <StatCards
            inventoryCount={inventoryCount}
            locationCount={locations.length}
            lowStockCount={lowStockCount}
            deletedCount={deletedCount}
            canManage={canManage}
          />

          <section className="content-grid">
            <article className="card">
              <h2>Low Stock</h2>

              {lowStock.length === 0 ? (
                <p>
                  No items are currently at or below their reorder point.
                </p>
              ) : (
                <div className="table-container">
                  <table className="dashboard-table">
                    <thead>
                      <tr>
                        <th>SKU</th>
                        <th>Item</th>
                        <th>Quantity</th>
                        <th>Reorder Point</th>
                      </tr>
                    </thead>
                    <tbody>
                      {lowStock.map((item) => (
                        <tr key={item.id}>
                          <td>
                            <Link to={`/items/${item.id}`}>
                              {item.sku}
                            </Link>
                          </td>
                          <td>{item.name}</td>
                          <td className="low-stock-value">
                            {item.quantity}
                          </td>
                          <td>{item.reorder_point}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <Link className="text-button" to="/items">
                Manage inventory →
              </Link>
            </article>

            <article className="card">
              <h2>Quick Actions</h2>

              <div className="quick-actions">
                <Link className="quick-action" to="/items">
                  <strong>Manage Inventory</strong>
                  <span>Search, view, and manage inventory items.</span>
                </Link>

                <Link className="quick-action" to="/locations">
                  <strong>View Locations</strong>
                  <span>Review available storage locations.</span>
                </Link>

                <Link className="quick-action" to="/reports">
                  <strong>View Reports</strong>
                  <span>Review low-stock inventory reports.</span>
                </Link>

                {canManage && (
                  <Link className="quick-action" to="/items/new">
                    <strong>Add Inventory</strong>
                    <span>Create a new inventory item.</span>
                  </Link>
                )}

                {canManage && (
                  <Link className="quick-action" to="/deleted-items">
                    <strong>View Deleted Items</strong>
                    <span>
                      Review and restore deleted inventory records.
                    </span>
                  </Link>
                )}
              </div>
            </article>
          </section>
        </>
      )}
    </>
  );
}