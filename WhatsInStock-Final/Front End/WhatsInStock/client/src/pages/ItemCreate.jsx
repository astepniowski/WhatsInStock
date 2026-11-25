import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { itemsApi, locationsApi } from "../api/api";
import ItemForm from "../components/ItemForm";

export default function ItemCreate() {
  const navigate = useNavigate();

  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    async function loadLocations() {
      setLoading(true);
      setError("");

      try {
        const response = await locationsApi.list(controller.signal);

        if (!controller.signal.aborted) {
          setLocations(response);
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(
            err.message || "Unable to load storage locations."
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

  async function createItem(payload) {
    const createdItem = await itemsApi.create(payload);

    if (!createdItem?.id) {
      throw new Error(
        "The server did not return the new item's ID."
      );
    }

    navigate(`/items/${createdItem.id}`, {
      replace: true,
      state: { success: "Inventory item created successfully." },
    });
  }

  return (
    <>
      <section className="page-header">
        <h1>Add Inventory Item</h1>
        <p>
          Create a new inventory item with a unique SKU and storage location.
        </p>
      </section>

      <section className="card">
        <p>
          <Link to="/items">← Back to Inventory</Link>
        </p>

        {error && (
          <div className="error-message" role="alert">
            {error}
          </div>
        )}

        {loading ? (
          <p>Loading storage locations...</p>
        ) : locations.length === 0 ? (
          <p>
            No storage locations are available. Contact an administrator
            to configure storage locations.
          </p>
        ) : (
          <ItemForm
            locations={locations}
            onSubmit={createItem}
            submitLabel="Create Item"
          />
        )}
      </section>
    </>
  );
}
