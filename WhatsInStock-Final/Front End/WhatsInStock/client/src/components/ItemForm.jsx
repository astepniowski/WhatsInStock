import { useState } from "react";

const EMPTY_FORM = {
  sku: "",
  name: "",
  quantity: "0",
  reorder_point: "0",
  location_id: "",
};

export default function ItemForm({
  initialValues,
  locations,
  onSubmit,
  submitLabel = "Save Item",
  isEditing = false,
}) {
  const [form, setForm] = useState(() => {
  if (initialValues) {
    return {
      sku: initialValues.sku ?? "",
      name: initialValues.name ?? "",
      quantity: String(initialValues.quantity ?? 0),
      reorder_point: String(initialValues.reorder_point ?? 0),
      location_id: String(initialValues.location_id ?? ""),
    };
  }

  return EMPTY_FORM;
});

const [fieldErrors, setFieldErrors] = useState({});
const [error, setError] = useState("");
const [saving, setSaving] = useState(false);

  function updateField(event) {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));

    setFieldErrors((previous) => ({
      ...previous,
      [name]: "",
    }));
  }

  function normalizeSku() {
    setForm((previous) => ({
      ...previous,
      sku: previous.sku.trim().toUpperCase(),
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setFieldErrors({});

    const quantity = Number(form.quantity);
    const reorderPoint = Number(form.reorder_point);
    const locationId = Number(form.location_id);

    if (!form.sku.trim()) {
      setFieldErrors({ sku: "SKU is required." });
      return;
    }

    if (!form.name.trim()) {
      setFieldErrors({ name: "Item name is required." });
      return;
    }

    if (
      !Number.isInteger(reorderPoint) ||
      reorderPoint < 0
    ) {
      setFieldErrors({
        reorder_point: "Enter a non-negative whole number.",
      });
      return;
    }

    if (
      !isEditing &&
      (!Number.isInteger(quantity) || quantity < 0)
    ) {
      setFieldErrors({
        quantity: "Enter a non-negative whole number.",
      });
      return;
    }

    if (!Number.isInteger(locationId) || locationId <= 0) {
      setFieldErrors({
        location_id: "Select a valid location.",
      });
      return;
    }

    const payload = {
      sku: form.sku.trim().toUpperCase(),
      name: form.name.trim(),
      reorder_point: reorderPoint,
      location_id: locationId,
    };

    if (!isEditing) {
      payload.quantity = quantity;
    }

    setSaving(true);

    try {
      await onSubmit(payload);
    } catch (err) {
      if (Array.isArray(err.fieldErrors)) {
        const mappedErrors = {};

        err.fieldErrors.forEach((item) => {
          const field = item.loc?.at(-1);

          if (field) {
            mappedErrors[field] = item.msg || "Invalid value.";
          }
        });

        setFieldErrors(mappedErrors);
      }

      setError(err.message || "Unable to save the inventory item.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="item-form" onSubmit={handleSubmit}>
      {error && (
        <div className="error-message" role="alert">
          {error}
        </div>
      )}

      <label>
        SKU
        <input
          name="sku"
          value={form.sku}
          onChange={updateField}
          onBlur={normalizeSku}
          maxLength={100}
          required
        />
        {fieldErrors.sku && (
          <small className="field-error">{fieldErrors.sku}</small>
        )}
      </label>

      <label>
        Item Name
        <input
          name="name"
          value={form.name}
          onChange={updateField}
          maxLength={150}
          required
        />
        {fieldErrors.name && (
          <small className="field-error">{fieldErrors.name}</small>
        )}
      </label>

      {!isEditing && (
        <label>
          Initial Quantity
          <input
            type="number"
            name="quantity"
            min="0"
            step="1"
            value={form.quantity}
            onChange={updateField}
            required
          />
          {fieldErrors.quantity && (
            <small className="field-error">{fieldErrors.quantity}</small>
          )}
        </label>
      )}

      {isEditing && (
        <label>
          Current Quantity
          <input
            type="number"
            value={form.quantity}
            readOnly
            disabled
          />
          <small>
            Use the stock adjustment feature on the item detail page to
            change inventory quantity.
          </small>
        </label>
      )}

      <label>
        Reorder Point
        <input
          type="number"
          name="reorder_point"
          min="0"
          step="1"
          value={form.reorder_point}
          onChange={updateField}
          required
        />
        {fieldErrors.reorder_point && (
          <small className="field-error">
            {fieldErrors.reorder_point}
          </small>
        )}
      </label>

      <label>
        Storage Location
        <select
          name="location_id"
          value={form.location_id}
          onChange={updateField}
          required
        >
          <option value="">Select a location</option>
          {locations.map((location) => (
            <option key={location.id} value={location.id}>
              {location.name}
            </option>
          ))}
        </select>
        {fieldErrors.location_id && (
          <small className="field-error">{fieldErrors.location_id}</small>
        )}
      </label>

      <div className="modal-actions">
        <button
          type="submit"
          className="primary-button"
          disabled={saving || locations.length === 0}
        >
          {saving ? "Saving..." : submitLabel}
        </button>
      </div>
    </form>
  );
}
