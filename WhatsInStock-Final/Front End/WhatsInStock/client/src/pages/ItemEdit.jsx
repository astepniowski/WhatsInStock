import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { itemsApi, locationsApi } from "../api/api";
import ItemForm from "../components/ItemForm";

export default function ItemEdit() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [item, setItem] = useState(null);
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    async function loadData() {
      setLoading(true);
      setError("");

      try {
        const [itemResponse, locationResponse] = await Promise.all([
          itemsApi.get(id, controller.signal),
          locationsApi.list(controller.signal),
        ]);

        if (!controller.signal.aborted) {
          setItem(itemResponse);
          setLocations(locationResponse);
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err.message || "Unable to load item information.");
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadData();

    return () => controller.abort();
  }, [id]);

  async function updateItem(formValues) {
    if (!item) {
      throw new Error("Item information is not available.");
    }

    const changes = {};

    const fields = [
      "sku",
      "name",
      "reorder_point",
      "location_id",
    ];

    for (const field of fields) {
      const oldValue =
        field === "location_id"
          ? Number(item[field])
          : field === "reorder_point"
            ? Number(item[field])
            : String(item[field]);

      const newValue =
        field === "location_id" || field === "reorder_point"
          ? Number(formValues[field])
          : String(formValues[field]);

      if (oldValue !== newValue) {
        changes[field] = newValue;
      }
    }

    if (Object.keys(changes).length === 0) {
      navigate(`/items/${id}`, { replace: true });
      return;
    }

    await itemsApi.update(id, changes);

    navigate(`/items/${id}`, {
      replace: true,
      state: { success: "Inventory item updated successfully." },
    });
  }

  if (loading) {
    return (
      <section className="card">
        <p>Loading item information...</p>
      </section>
    );
  }

  if (error || !item) {
    return (
      <section className="card">
        <div className="error-message" role="alert">
          {error || "Inventory item not found."}
        </div>
        <Link to="/items">Back to Inventory</Link>
      </section>
    );
  }

  return (
    <>
      <section className="page-header">
        <h1>Edit Inventory Item</h1>
        <p>
          Update the SKU, item name, reorder point, or storage location.
        </p>
      </section>

      <section className="card">
        <p>
          <Link to={`/items/${id}`}>← Back to Item Details</Link>
        </p>

        <ItemForm
          initialValues={item}
          locations={locations}
          onSubmit={updateItem}
          submitLabel="Save Changes"
          isEditing
        />
      </section>
    </>
  );
}
