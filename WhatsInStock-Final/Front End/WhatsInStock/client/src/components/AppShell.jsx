
import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AccountSettings from "../pages/AccountSettings";

const NAVIGATION = [
  { label: "Dashboard", path: "/" },
  { label: "Inventory", path: "/items" },
  { label: "Locations", path: "/locations" },
  { label: "Reports", path: "/reports" },
  {
    label: "Deleted Items",
    path: "/deleted-items",
    roles: ["manager", "admin"],
  },
  {
    label: "User Management",
    path: "/users",
    roles: ["admin"],
  },
];

export default function AppShell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [accountSettingsOpen, setAccountSettingsOpen] = useState(false);

  const navigation = NAVIGATION.filter(
    (item) => !item.roles || item.roles.includes(user?.role)
  );

  function handleSignOut() {
    logout();
    setUserMenuOpen(false);
    setAccountSettingsOpen(false);
    navigate("/login", { replace: true });
  }

  function openAccountSettings() {
    setUserMenuOpen(false);
    setAccountSettingsOpen(true);
  }

  return (
    <div className="app">
      <nav className="navbar">
        <div className="brand">📦 WhatsInStock</div>

        <div className="nav-links">
          {navigation.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === "/"}
              className={({ isActive }) =>
                `nav-link ${isActive ? "active" : ""}`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </div>

        <div className="user-menu-container">
          <button
            className="user"
            type="button"
            aria-expanded={userMenuOpen}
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
                onClick={openAccountSettings}
              >
                Account Settings
              </button>

              <button
                type="button"
                className="user-signout"
                onClick={handleSignOut}
              >
                Sign Out
              </button>
            </div>
          )}
        </div>
      </nav>

      <main className="page-container">
        <Outlet />
      </main>

      {accountSettingsOpen && (
        <AccountSettings
          onClose={() => setAccountSettingsOpen(false)}
        />
      )}
    </div>
  );
}