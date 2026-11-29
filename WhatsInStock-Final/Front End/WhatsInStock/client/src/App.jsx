import { Navigate, Route, Routes } from "react-router-dom";
import "./App.css";

import ProtectedRoute from "./auth/ProtectedRoute";
import AppShell from "./components/AppShell";

import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Items from "./pages/Items";
import ItemCreate from "./pages/ItemCreate";
import ItemDetail from "./pages/ItemDetail";
import ItemEdit from "./pages/ItemEdit";
import Locations from "./pages/Locations";
import Reports from "./pages/Reports";
import DeletedItems from "./pages/DeletedItems";
import UserManagement from "./pages/UserManagement";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route index element={<Dashboard />} />

          {/* Inventory */}
          <Route path="items" element={<Items />} />
          <Route path="items/:id" element={<ItemDetail />} />

          {/* Manager and Admin */}
          <Route
            element={
              <ProtectedRoute allowedRoles={["manager", "admin"]} />
            }
          >
            <Route path="items/new" element={<ItemCreate />} />
            <Route path="items/:id/edit" element={<ItemEdit />} />
            <Route path="deleted-items" element={<DeletedItems />} />
          </Route>

          {/* Admin Only */}
          <Route
            element={<ProtectedRoute allowedRoles={["admin"]} />}
          >
            <Route path="users" element={<UserManagement />} />
          </Route>

          {/* General Pages */}
          <Route path="locations" element={<Locations />} />
          <Route path="reports" element={<Reports />} />
        </Route>
      </Route>

      {/* Unknown routes */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}