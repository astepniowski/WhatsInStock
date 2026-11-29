
import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "/api/v1";

const TOKEN_KEY = "whatsinstock_access_token";

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
  timeout: 15000,
});

// Attach the current session token to authenticated requests.
api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem(TOKEN_KEY);

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

// Normalize API errors and handle expired/invalid sessions.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Preserve intentional request cancellation.
    if (
      axios.isCancel(error) ||
      error.code === "ERR_CANCELED"
    ) {
      return Promise.reject(error);
    }

    const status = error.response?.status;
    const rawDetail = error.response?.data?.detail;
    const isLoginRequest =
      error.config?.url?.includes("/auth/login");

    if (status === 401 && !isLoginRequest) {
      sessionStorage.removeItem(TOKEN_KEY);

      if (window.location.pathname !== "/login") {
        window.location.assign("/login?expired=true");
      }
    }

    const fieldErrors =
      status === 422 && Array.isArray(rawDetail)
        ? rawDetail
        : [];

    const message = Array.isArray(rawDetail)
      ? "Please correct the highlighted fields."
      : rawDetail ||
        error.response?.data?.error ||
        error.message ||
        "An unexpected API error occurred.";

    return Promise.reject({
      status: status ?? 0,
      detail: message,
      message,
      fieldErrors,
    });
  }
);

// Authentication
export const authApi = {
  login: async (credentials) => {
    const response = await api.post(
      "/auth/login",
      credentials
    );
    return response.data;
  },

  // Use the existing authenticated current-user endpoint.
  me: async () => {
    const response = await api.get("/users/me");
    return response.data;
  },
};

// Inventory
export const itemsApi = {
  list: async (params = {}, signal) => {
    const response = await api.get("/items", {
      params,
      signal,
    });
    return response.data;
  },

  get: async (id, signal) => {
    const response = await api.get(`/items/${id}`, {
      signal,
    });
    return response.data;
  },

  create: async (item) => {
    const response = await api.post("/items", item);
    return response.data;
  },

  update: async (id, changes) => {
    const response = await api.patch(
      `/items/${id}`,
      changes
    );
    return response.data;
  },

  delete: async (id) => {
    const response = await api.delete(`/items/${id}`);
    return response.data;
  },

  adjust: async (id, adjustment) => {
    const response = await api.post(
      `/items/${id}/adjust`,
      adjustment
    );
    return response.data;
  },

  history: async (id, params = {}, signal) => {
    const response = await api.get(
      `/items/${id}/history`,
      { params, signal }
    );
    return response.data;
  },

  deleted: async (params = {}, signal) => {
    const response = await api.get("/items/deleted", {
      params,
      signal,
    });
    return response.data;
  },

  restore: async (id) => {
    const response = await api.post(
      `/items/${id}/restore`
    );
    return response.data;
  },
};

// Locations
export const locationsApi = {
  list: async (signal) => {
    const response = await api.get("/locations", {
      signal,
    });
    return response.data;
  },

  create: async (location) => {
    const response = await api.post("/locations", location);
    return response.data;
  },

  update: async (id, changes) => {
    const response = await api.put(
      `/locations/${id}`,
      changes
    );
    return response.data;
  },

  delete: async (id) => {
    const response = await api.delete(`/locations/${id}`);
    return response.data;
  },
};

// Reports
export const reportsApi = {
  lowStock: async (params = {}, signal) => {
    const response = await api.get(
      "/reports/low-stock",
      { params, signal }
    );
    return response.data;
  },
};

// User Management and Account Settings
export const userApi = {
  list: async () => {
    const response = await api.get("/users");
    return response.data;
  },

  getMe: async () => {
    const response = await api.get("/users/me");
    return response.data;
  },

  create: async (user) => {
    const response = await api.post("/users", user);
    return response.data;
  },

  update: async (id, changes) => {
    const response = await api.put(
      `/users/${id}`,
      changes
    );
    return response.data;
  },

  updateStatus: async (id, status) => {
    const response = await api.patch(
      `/users/${id}/status`,
      status
    );
    return response.data;
  },

  changePassword: async (passwordData) => {
    const response = await api.put(
      "/users/me/password",
      passwordData
    );
    return response.data;
  },
};

export default api;
