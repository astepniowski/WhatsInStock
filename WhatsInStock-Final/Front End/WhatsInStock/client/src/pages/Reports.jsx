import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { itemsApi, locationsApi, reportsApi } from "../api/api";

const REPORT_PAGE_SIZE = 200;

export default function Reports() {
  const [inventoryCount, setInventoryCount] = useState(0);
  const [locations, setLocations] = useState([]);
  const [lowStock, setLowStock] = useState([]);
  const [lowStockCount, setLowStockCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    async function loadAllLowStockItems() {
      const firstPage = await reportsApi.lowStock(
        { limit: REPORT_PAGE_SIZE, offset: 0 },
        controller.signal
      );

      const allItems = [...firstPage.items];

      for (
        let offset = REPORT_PAGE_SIZE;
        offset < firstPage.total;
        offset += REPORT_PAGE_SIZE
      ) {
        if (controller.signal.aborted) return null;

        const page = await reportsApi.lowStock(
          { limit: REPORT_PAGE_SIZE, offset },
          controller.signal
        );

        allItems.push(...page.items);
      }

      return {
        total: firstPage.total,
        items: allItems,
      };
    }

    async function loadReports() {
      setLoading(true);
      setError("");

      try {
        const [
          inventoryResponse,
          locationResponse,
          lowStockResponse,
        ] = await Promise.all([
          itemsApi.list({ limit: 1 }, controller.signal),
          locationsApi.list(controller.signal),
          loadAllLowStockItems(),
        ]);

        if (controller.signal.aborted || !lowStockResponse) return;

        setInventoryCount(inventoryResponse.total);
        setLocations(locationResponse);
        setLowStock(lowStockResponse.items);
        setLowStockCount(lowStockResponse.total);
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err.message || "Unable to load inventory reports.");
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadReports();

    return () => controller.abort();
  }, []);

  const locationStats = locations.map((location) => {
    const matchingItems = lowStock.filter(
      (item) => Number(item.location_id) === Number(location.id)
    );

    return {
      id: location.id,
      name: location.name,
      lowStockCount: matchingItems.length,
    };
  });

  return (
    <>
      <section className="page-header">
        <h1>Inventory Reports</h1>
        <p>
          Review inventory levels, storage locations, and low-stock items.
        </p>
      </section>

      {error && (
        <div className="error-message" role="alert">
          {error}
        </div>
      )}

      {loading ? (
        <section className="card">
          <p>Loading inventory reports...</p>
        </section>
      ) : (
        <>
          <section className="stats-grid">
            {[
              ["Total Inventory Items", inventoryCount],
              ["Low Stock Items", lowStockCount],
              ["Storage Locations", locations.length],
            ].map(([label, value]) => (
              <article className="card stat-card" key={label}>
                <h3>{label}</h3>
                <div className="stat-value">{value}</div>
              </article>
            ))}
          </section>

          <section className="content-grid">
            <article className="card">
              <h2>Low Stock by Location</h2>

              <div className="table-container">
                <table className="dashboard-table">
                  <thead>
                    <tr>
                      <th>Location</th>
                      <th>Low Stock Items</th>
                    </tr>
                  </thead>

                  <tbody>
                    {locationStats.map((location) => (
                      <tr key={location.id}>
                        <td>{location.name}</td>
                        <td>{location.lowStockCount}</td>
                      </tr>
                    ))}

                    {locationStats.length === 0 && (
                      <tr>
                        <td colSpan="2">No locations available.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </article>

            <article className="card">
              <h2>Inventory Overview</h2>
              <p>
                There are currently {inventoryCount} inventory items
                distributed across {locations.length} storage locations.
              </p>
              <p>
                {lowStockCount} item(s) are at or below their
                configured reorder points.
              </p>
              <Link to="/items" className="text-button">
                View Inventory →
              </Link>
            </article>
          </section>

          <section className="card report-table-card">
            <h2>Low Stock Report</h2>
            <p className="report-description">
              Items at or below their configured reorder points.
            </p>

            <div className="table-container">
              <table className="inventory-table">
                <thead>
                  <tr>
                    <th>SKU</th>
                    <th>Item Name</th>
                    <th>Quantity</th>
                    <th>Reorder Point</th>
                    <th>Location</th>
                  </tr>
                </thead>

                <tbody>
                  {lowStock.map((item) => {
                    const locationName =
                      locations.find(
                        (location) =>
                          Number(location.id) === Number(item.location_id)
                      )?.name || `Location ${item.location_id}`;

                    return (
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
                        <td>{locationName}</td>
                      </tr>
                    );
                  })}

                  {lowStock.length === 0 && (
                    <tr>
                      <td colSpan="5">No low-stock items.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </>
  );
}