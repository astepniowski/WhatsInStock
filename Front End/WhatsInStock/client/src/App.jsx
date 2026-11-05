import { useEffect, useState } from "react";
import "./App.css";
import Locations from "./pages/Locations";
import UserManagement from "./pages/UserManagement";
import AccountSettings from "./pages/AccountSettings";

const API = "/api/v1";
const PAGES = ["Dashboard", "Inventory", "Locations", "Reports"];

const EMPTY_ITEM = {
  item_id: "",
  item_name: "",
  category: "Electronics",
  current_stock: "0",
  minimum_stock: "10",
  location: "",
};

async function apiRequest(path, options = {}) {
  const token = localStorage.getItem("whatsinstock_access_token");

  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed (${response.status}).`);
  }

  if (response.status === 204) return null;
  return response.json();
}

function Navbar({
  activePage,
  setActivePage,
  user,
  onSignOut,
}) {
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [showProfile, setShowProfile] = useState(false);

  const pages = [
    "Dashboard",
    "Inventory",
    "Locations",
    "Reports",
    ...(user?.role === "admin" ? ["User Management"] : []),
  ];

  return (
    <nav className="navbar">
      <div className="brand">📦 WhatsInStock</div>

      <div className="nav-links">
        {pages.map((page) => (
          <button
            key={page}
            className={`nav-link ${
              activePage === page ? "active" : ""
            }`}
            onClick={() => setActivePage(page)}
          >
            {page}
          </button>
        ))}
      </div>

      <div className="user-menu-container">
        <button
          className="user"
          type="button"
          onClick={() => setUserMenuOpen((previous) => !previous)}
        >
          👤 {user?.username || "User"} ▾
        </button>

        {userMenuOpen && (
          <div className="user-dropdown">
            <div className="user-dropdown-header">
              <strong>{user?.username || "User"}</strong>
              <span>{user?.role || "Account"}</span>
            </div>

            <button
              type="button"
              onClick={() => {
                setShowProfile(true);
                setUserMenuOpen(false);
              }}
            >
              My Profile
            </button>

            <button
              type="button"
              onClick={() => {
                setShowSettings(true);
                setUserMenuOpen(false);
              }}
            >
              Account Settings
            </button>

            <button
              type="button"
              className="user-signout"
              onClick={onSignOut}
            >
              Sign Out
            </button>
          </div>
        )}
      </div>

      {showProfile && (
        <div
          className="user-modal-backdrop"
          onClick={() => setShowProfile(false)}
        >
          <section
            className="user-modal"
            onClick={(event) => event.stopPropagation()}
          >
            <h2>My Profile</h2>
            <p>
              <strong>Username:</strong> {user?.username}
            </p>
            <p>
              <strong>Role:</strong> {user?.role}
            </p>
            <button onClick={() => setShowProfile(false)}>
              Close
            </button>
          </section>
        </div>
      )}

      {showSettings && (
        <AccountSettings
          onClose={() => setShowSettings(false)}
        />
      )}
    </nav>
  );
}

function PageHeader({ title, description }) {
  return (
    <section className="page-header">
      <h1>{title}</h1>
      <p>{description}</p>
    </section>
  );
}

function StatCards({ inventory, locations, includeDescriptions = false }) {
  const totalUnits = inventory.reduce(
    (sum, item) => sum + Number(item.current_stock || 0),
    0
  );

  const lowStockCount = inventory.filter(
    (item) => Number(item.current_stock) <= Number(item.minimum_stock)
  ).length;

  const stats = [
    ["Total Inventory Items", inventory.length, "Different items being tracked"],
    ["Total Units in Stock", totalUnits, "Combined current inventory"],
    ["Low Stock Items", lowStockCount, "Items at or below minimum"],
    ["Locations", locations.length, "Storage locations"],
  ];

  return (
    <section className="stats-grid">
      {stats.map(([label, value, description]) => (
        <article className="card stat-card" key={label}>
          <h3>{label}</h3>
          <div className="stat-value">{value}</div>
          {includeDescriptions && <p>{description}</p>}
        </article>
      ))}
    </section>
  );
}

function Dashboard({ inventory, locations, navigate }) {
  const lowStock = inventory.filter(
    (item) => Number(item.current_stock) <= Number(item.minimum_stock)
  );

  return (
    <>
      <PageHeader
        title="Dashboard"
        description="Welcome to WhatsInStock. Here's an overview of your inventory."
      />

      <StatCards
        inventory={inventory}
        locations={locations}
        includeDescriptions
      />

      <section className="content-grid">
        <article className="card">
          <h2>Low Stock</h2>

          {lowStock.length === 0 ? (
            <p>No items are currently at or below their minimum stock level.</p>
          ) : (
            <div className="table-container">
              <table className="dashboard-table">
                <thead>
                  <tr>
                    <th>Item</th>
                    <th>Current</th>
                    <th>Minimum</th>
                    <th>Location</th>
                  </tr>
                </thead>
                <tbody>
                  {lowStock.map((item) => (
                    <tr key={item.id}>
                      <td>{item.item_name}</td>
                      <td className="low-stock-value">{item.current_stock}</td>
                      <td>{item.minimum_stock}</td>
                      <td>{item.location}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <button className="text-button" onClick={() => navigate("Inventory")}>
            Manage inventory →
          </button>
        </article>

        <article className="card">
          <h2>Quick Actions</h2>
          <div className="quick-actions">
            <button className="quick-action" onClick={() => navigate("Inventory")}>
              📦 <strong>Manage Inventory</strong>
              <span>Add, edit, search, and delete items.</span>
            </button>
            <button className="quick-action" onClick={() => navigate("Locations")}>
              📍 <strong>Manage Locations</strong>
              <span>Manage your inventory storage locations.</span>
            </button>
            <button className="quick-action" onClick={() => navigate("Reports")}>
              📊 <strong>View Reports</strong>
              <span>Review inventory reports and information.</span>
            </button>
            <button className="quick-action" onClick={() => navigate("Inventory")}>
              ➕ <strong>Add Inventory</strong>
              <span>Open inventory management to add an item.</span>
            </button>
          </div>
        </article>
      </section>
    </>
  );
}

function InventoryPage({ inventory, locations, refreshData }) {
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [form, setForm] = useState(EMPTY_ITEM);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const [loadingNextId, setLoadingNextId] = useState(false);

  const categories = [
    ...new Set(inventory.map((item) => item.category).filter(Boolean)),
  ];

  const availableLocations = locations.filter(
    (location) => location.location_name
  );

  const filteredItems = inventory.filter((item) => {
    const text = [
      item.item_id,
      item.item_name,
      item.category,
      item.location,
    ].join(" ").toLowerCase();

    return (
      text.includes(search.toLowerCase()) &&
      (categoryFilter === "All" || item.category === categoryFilter)
    );
  });

  async function openAdd() {
    setEditingItem(null);
    setForm({
      ...EMPTY_ITEM,
      item_id: "Generating...",
      location: "",
    });
    setError("");
    setMessage("");
    setModalOpen(true);
    setLoadingNextId(true);

    try {
      const response = await apiRequest("/items/next-id");
      if (!response?.item_id) {
        throw new Error("The server did not return the next Item ID.");
      }

      setForm((previous) => ({
        ...previous,
        item_id: response.item_id,
      }));
    } catch (err) {
      setForm((previous) => ({
        ...previous,
        item_id: "",
      }));
      setError(err.message || "Unable to generate the next Item ID.");
    } finally {
      setLoadingNextId(false);
    }
  }

  function openEdit(item) {
    setEditingItem(item);
    setForm({
      item_id: item.item_id || "",
      item_name: item.item_name || "",
      category: item.category || "Electronics",
      current_stock: String(item.current_stock ?? 0),
      minimum_stock: String(item.minimum_stock ?? 0),
      location: item.location || "",
    });
    setError("");
    setMessage("");
    setModalOpen(true);
  }

  function updateField(event) {
    setForm((previous) => ({
      ...previous,
      [event.target.name]: event.target.value,
    }));
  }

  async function saveItem(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");

    try {
      if (availableLocations.length === 0) {
        throw new Error("Add a storage location before saving inventory.");
      }

      const validLocation = availableLocations.some(
        (location) => location.location_name === form.location
      );

      if (!validLocation) {
        throw new Error("Please select an available storage location.");
      }

      if (!form.item_name.trim()) {
        throw new Error("Item name is required.");
      }

      const currentStock = Number(form.current_stock);
      const minimumStock = Number(form.minimum_stock);

      if (
        !Number.isInteger(currentStock) ||
        !Number.isInteger(minimumStock) ||
        currentStock < 0 ||
        minimumStock < 0
      ) {
        throw new Error("Stock values must be non-negative whole numbers.");
      }

      const payload = {
        item_name: form.item_name.trim(),
        category: form.category,
        minimum_stock: minimumStock,
        location: form.location,
      };

      if (editingItem) {
        await apiRequest(`/items/${editingItem.id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
      } else {
        await apiRequest("/items", {
          method: "POST",
          body: JSON.stringify({
            ...payload,
            current_stock: currentStock,
          }),
        });
      }

      setModalOpen(false);
      setEditingItem(null);
      setMessage(
        editingItem ? "Inventory item updated." : "Inventory item added."
      );

      await refreshData();
    } catch (err) {
      setError(err.message || "Unable to save inventory item.");
    } finally {
      setSaving(false);
    }
  }

  async function deleteItem(item) {
    if (!window.confirm(`Delete "${item.item_name}"?`)) return;

    setError("");
    setMessage("");

    try {
      await apiRequest(`/items/${item.id}`, { method: "DELETE" });
      setMessage("Inventory item deleted.");
      await refreshData();
    } catch (err) {
      setError(err.message || "Unable to delete inventory item.");
    }
  }

    return (
    <>
      <PageHeader
        title="Inventory Management"
        description="Search, track, and manage your inventory items."
      />

      <section className="card inventory-panel">
        <div className="inventory-toolbar">
          <input
            className="inventory-search"
            type="search"
            placeholder="Search by item, ID, category, or location..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />

          <select
            className="inventory-filter"
            value={categoryFilter}
            onChange={(event) => setCategoryFilter(event.target.value)}
          >
            <option value="All">All Categories</option>
            {categories.map((category) => (
              <option key={category} value={category}>
                {category}
              </option>
            ))}
          </select>

          <button className="primary-button" onClick={openAdd}>
            + Add Inventory
          </button>
        </div>

        {message && (
          <div className="success-message" role="status">{message}</div>
        )}
        {error && (
          <div className="error-message" role="alert">{error}</div>
        )}

        <p className="inventory-count">
          Showing {filteredItems.length} of {inventory.length} items
        </p>

        <div className="table-container">
          <table className="inventory-table">
            <thead>
              <tr>
                <th>Item ID</th>
                <th>Item Name</th>
                <th>Category</th>
                <th>Current Stock</th>
                <th>Minimum Stock</th>
                <th>Location</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredItems.map((item) => (
                <tr key={item.id}>
                  <td>{item.item_id}</td>
                  <td>{item.item_name}</td>
                  <td>{item.category}</td>
                  <td className={
                    Number(item.current_stock) <= Number(item.minimum_stock)
                      ? "low-stock-value"
                      : ""
                  }>
                    {item.current_stock}
                  </td>
                  <td>{item.minimum_stock}</td>
                  <td>{item.location}</td>
                  <td>
                    <div className="table-actions">
                      <button className="edit-button" onClick={() => openEdit(item)}>
                        Edit
                      </button>
                      <button className="delete-button" onClick={() => deleteItem(item)}>
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {filteredItems.length === 0 && (
                <tr>
                  <td colSpan="7">No matching inventory items found.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {modalOpen && (
        <div className="modal-overlay">
          <section className="inventory-modal" role="dialog" aria-modal="true">
            <div className="modal-heading">
              <h2>{editingItem ? "Edit Inventory Item" : "Add Inventory Item"}</h2>
              <button
                className="close-button"
                type="button"
                onClick={() => setModalOpen(false)}
                aria-label="Close dialog"
              >
                ×
              </button>
            </div>

            <form onSubmit={saveItem}>
              <label>
                Item ID
                <input
                  name="item_id"
                  value={form.item_id}
                  readOnly
                  placeholder={loadingNextId ? "Generating Item ID..." : "Assigned automatically"}
                  aria-describedby="item-id-help"
                />
                {!editingItem && (
                  <small id="item-id-help">
                    {loadingNextId
                      ? "Generating the next available Item ID..."
                      : "Automatically assigned by WhatsInStock."}
                  </small>
                )}
              </label>

              <label>
                Item Name
                <input
                  name="item_name"
                  value={form.item_name}
                  onChange={updateField}
                  required
                />
              </label>

              <label>
                Category
                <select
                  name="category"
                  value={form.category}
                  onChange={updateField}
                  required
                >
                  {[
                    "Electronics",
                    "Office Supplies",
                    "Furniture",
                    "Equipment",
                    "Other",
                  ].map((category) => (
                    <option key={category} value={category}>{category}</option>
                  ))}
                </select>
              </label>

              <div className="form-two-columns">
                <label>
                  Current Stock
                  <input
                    type="number"
                    min="0"
                    step="1"
                    name="current_stock"
                    value={form.current_stock}
                    onChange={updateField}
                    required
                  />
                </label>

                <label>
                  Minimum Stock
                  <input
                    type="number"
                    min="0"
                    step="1"
                    name="minimum_stock"
                    value={form.minimum_stock}
                    onChange={updateField}
                    required
                  />
                </label>
              </div>

              <label>
                Location
                <select
                  name="location"
                  value={form.location}
                  onChange={updateField}
                  required
                  disabled={availableLocations.length === 0}
                >
                  <option value="">
                    {availableLocations.length === 0
                      ? "No locations available — add a location first"
                      : "Select a location"}
                  </option>

                  {availableLocations.map((location) => (
                    <option
                      key={
                        location.id ??
                        location.location_id ??
                        location.location_name
                      }
                      value={location.location_name}
                    >
                      {location.location_name}
                    </option>
                  ))}
                </select>

                {availableLocations.length === 0 && (
                  <small>
                    Go to Locations and add a storage location before adding
                    inventory.
                  </small>
                )}
              </label>

              {error && (
                <div className="error-message" role="alert">{error}</div>
              )}

              <div className="modal-actions">
                <button
                  className="primary-button"
                  type="submit"
                  disabled={saving || loadingNextId || availableLocations.length === 0}
                >
                  {saving ? "Saving..." : "Save Item"}
                </button>

                <button
                  className="cancel-button"
                  type="button"
                  onClick={() => setModalOpen(false)}
                >
                  Cancel
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </>
  );
}

function ReportsPage({ inventory, locations }) {
  const totalUnits = inventory.reduce(
    (sum, item) => sum + Number(item.current_stock || 0),
    0
  );

  const lowStock = inventory.filter(
    (item) => Number(item.current_stock) <= Number(item.minimum_stock)
  );

  const categories = Object.values(
    inventory.reduce((result, item) => {
      const name = item.category || "Uncategorized";

      if (!result[name]) {
        result[name] = { name, items: 0, units: 0 };
      }

      result[name].items += 1;
      result[name].units += Number(item.current_stock || 0);
      return result;
    }, {})
  ).sort((a, b) => b.units - a.units);

  const locationStats = locations.map((location) => {
    const items = inventory.filter(
      (item) => item.location === location.location_name
    );

    return {
      name: location.location_name,
      items: items.length,
      units: items.reduce(
        (sum, item) => sum + Number(item.current_stock || 0),
        0
      ),
    };
  });

  const maxCategoryUnits = Math.max(
    1,
    ...categories.map((category) => category.units)
  );

  return (
    <>
      <PageHeader
        title="Inventory Reports"
        description="Review inventory levels, categories, locations, and low-stock items."
      />

      <section className="stats-grid">
        {[
          ["Total Inventory Items", inventory.length],
          ["Total Units", totalUnits],
          ["Low Stock Items", lowStock.length],
          ["Locations", locations.length],
        ].map(([label, value]) => (
          <article className="card stat-card" key={label}>
            <h3>{label}</h3>
            <div className="stat-value">{value}</div>
          </article>
        ))}
      </section>

      <section className="content-grid reports-grid">
        <article className="card">
          <h2>Inventory by Category</h2>
          {categories.length === 0 ? (
            <p>No inventory categories available.</p>
          ) : (
            <div className="category-list">
              {categories.map((category) => (
                <div className="category-row" key={category.name}>
                  <div className="category-labels">
                    <strong>{category.name}</strong>
                    <span>
                      {category.items} item(s) — {category.units} unit(s)
                    </span>
                  </div>
                  <div
                    className="category-bar-track"
                    role="progressbar"
                    aria-label={`${category.name} units`}
                    aria-valuemin={0}
                    aria-valuemax={maxCategoryUnits}
                    aria-valuenow={category.units}
                  >
                    <div
                      className="category-bar"
                      style={{
                        width: `${(category.units / maxCategoryUnits) * 100}%`,
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </article>

        <article className="card">
          <h2>Inventory by Location</h2>
          <div className="table-container">
            <table className="dashboard-table">
              <thead>
                <tr>
                  <th>Location</th>
                  <th>Items</th>
                  <th>Units</th>
                </tr>
              </thead>
              <tbody>
                {locationStats.map((location) => (
                  <tr key={location.name}>
                    <td>{location.name}</td>
                    <td>{location.items}</td>
                    <td>{location.units}</td>
                  </tr>
                ))}
                {locationStats.length === 0 && (
                  <tr><td colSpan="3">No locations available.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </article>
      </section>

      <section className="card report-table-card">
        <h2>Low Stock Report</h2>
        <p className="report-description">
          Items at or below their configured minimum stock levels.
        </p>
        <div className="table-container">
          <table className="inventory-table">
            <thead>
              <tr>
                <th>Item ID</th>
                <th>Item Name</th>
                <th>Category</th>
                <th>Current Stock</th>
                <th>Minimum Stock</th>
                <th>Location</th>
              </tr>
            </thead>
            <tbody>
              {lowStock.map((item) => (
                <tr key={item.id}>
                  <td>{item.item_id}</td>
                  <td>{item.item_name}</td>
                  <td>{item.category}</td>
                  <td className="low-stock-value">{item.current_stock}</td>
                  <td>{item.minimum_stock}</td>
                  <td>{item.location}</td>
                </tr>
              ))}
              {lowStock.length === 0 && (
                <tr><td colSpan="6">No low-stock items.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}

export default function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [inventory, setInventory] = useState([]);
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [token, setToken] = useState(() => localStorage.getItem("whatsinstock_access_token") || "");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loggingIn, setLoggingIn] = useState(false);
  const [currentUser, setCurrentUser] = useState(null);

  async function loadInventoryData() {
    const [inventoryResponse, locationResponse] = await Promise.all([
      apiRequest("/items"),
      apiRequest("/locations"),
    ]);

    if (
      !inventoryResponse ||
      !Array.isArray(inventoryResponse.items) ||
      !Array.isArray(locationResponse)
    ) {
      throw new Error("The server returned an unexpected data format.");
    }

    return {
      inventory: inventoryResponse.items,
      locations: locationResponse.map((location) => ({
        ...location,
        location_name: location.location_name ?? location.name ?? "",
      })),
    };
  }

  async function refreshData() {
    const data = await loadInventoryData();
    setInventory(data.inventory);
    setLocations(data.locations);
  }

  useEffect(() => {
    let active = true;

    async function initialize() {
      if (!token) {
        setLoading(false);
        return;
      }

      setLoading(true);
      setError("");

      try {
        const data = await loadInventoryData();
        const userData = await apiRequest("/auth/me");

        if (active) {
          setInventory(data.inventory);
          setLocations(data.locations);
          setCurrentUser(userData);
        }
      } catch (err) {
        if (active) {
          setError(err.message || "Unable to load data.");

          if (err.message.includes("401")) {
            localStorage.removeItem("whatsinstock_access_token");
            setToken("");
          }
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    initialize();
    return () => {
      active = false;
    };
  }, [token]);

  async function handleLogin(event) {
    event.preventDefault();
    setLoggingIn(true);
    setError("");

    try {
      const response = await fetch(`${API}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: username.trim(), password }),
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data.detail || data.error || "Login failed. Check your username and password.");
      }

      if (!data.access_token) {
        throw new Error("The server did not return an access token.");
      }

      localStorage.setItem("whatsinstock_access_token", data.access_token);
      setToken(data.access_token);
      setPassword("");
    } catch (err) {
      setError(err.message || "Unable to sign in.");
    } finally {
      setLoggingIn(false);
    }
  }

  async function handleRefresh() {
    try {
      setError("");
      await refreshData();
    } catch (err) {
      setError(err.message || "Unable to refresh data.");
      throw err;
    }
  }

  if (!token) {
    return (
      <div className="app">
        <main className="page-container">
          <section className="card login-card">
            <PageHeader
              title="WhatsInStock Login"
              description="Sign in to manage your inventory."
            />

            <form onSubmit={handleLogin}>
              <label>
                Username
                <input
                  type="text"
                  value={username}
                  onChange={(event) => setUsername(event.target.value)}
                  autoComplete="username"
                  required
                />
              </label>

              <label>
                Password
                <input
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  autoComplete="current-password"
                  required
                />
              </label>

              {error && (
                <div className="error-message" role="alert">
                  {error}
                </div>
              )}

              <button type="submit" disabled={loggingIn}>
                {loggingIn ? "Signing in..." : "Sign In"}
              </button>
            </form>
          </section>
        </main>
      </div>
    );
  }

  return (
    <div className="app">
      <Navbar
        activePage={activePage}
        setActivePage={setActivePage}
        user={currentUser}
        onSignOut={() => {
          localStorage.removeItem("whatsinstock_access_token");
          setToken("");
          setCurrentUser(null);
          setInventory([]);
          setLocations([]);
          setActivePage("Dashboard");
    }}
  />

      <main className="page-container">
        {loading ? (
          <PageHeader
            title="Loading WhatsInStock..."
            description="Loading your inventory data."
          />
        ) : (
          <>
            {error && (
              <div className="error-message" role="alert">
                {error}
                <button onClick={() => setError("")} aria-label="Dismiss error">
                  ×
                </button>
              </div>
            )}

            {activePage === "Dashboard" && (
              <Dashboard
                inventory={inventory}
                locations={locations}
                navigate={setActivePage}
              />
            )}

            {activePage === "Inventory" && (
              <InventoryPage
                inventory={inventory}
                locations={locations}
                refreshData={handleRefresh}
              />
            )}

            {activePage === "Locations" && (
              <Locations onRefresh={handleRefresh} />
            )}

            {activePage === "Reports" && (
              <ReportsPage inventory={inventory} locations={locations} />
            )}

            {activePage === "User Management" &&
              currentUser?.role === "admin" && (
                <UserManagement />
              )}

            {activePage === "User Management" &&
              currentUser?.role !== "admin" && (
               <PageHeader
                title="Access Denied"
                description="You do not have permission to access User Management."
              />
              )}
          </>
        )}
      </main>
    </div>
  );
}
