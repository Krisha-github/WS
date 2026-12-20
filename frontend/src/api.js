const envBase = import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || "";
const API_BASE = (envBase || (import.meta.env.DEV ? "http://localhost:8000" : "")).replace(/\/$/, "");

export const SUPPORTED_STATES = ["Assam", "Meghalaya", "Arunachal Pradesh"];

export const RESOURCES = [
  { value: "blankets", label: "Blankets", icon: "🧣" },
  { value: "warm_clothes", label: "Warm Clothes", icon: "🧥" },
  { value: "tarpaulin_sheets", label: "Tarpaulin Sheets", icon: "⛺" },
];

export function formatResource(res) {
  const found = RESOURCES.find((r) => r.value === res);
  return found ? found.label : res;
}

export function formatDistance(meters) {
  if (meters == null) return "—";
  if (meters < 1000) return `${meters} m`;
  return `${(meters / 1000).toFixed(1)} km`;
}

export function formatResourcesSummary(resources) {
  if (!resources) return "—";
  const parts = RESOURCES.filter((r) => Number(resources[r.value] || 0) > 0).map(
    (r) => `${resources[r.value]} ${r.label}`
  );
  return parts.length > 0 ? parts.join(", ") : "None";
}

async function request(path, { method = "GET", role = null, body } = {}) {
  const headers = {};
  if (role) {
    headers["X-Dev-Role"] = role;
    headers["X-Dev-User-Id"] = `local-${role.toLowerCase()}-1`;
    headers["X-Dev-Email"] = `${role.toLowerCase()}@warmshare.local`;
  }
  const init = { method, headers };
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }

  const res = await fetch(`${API_BASE}${path}`, init);
  const text = await res.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { raw: text };
    }
  }

  if (!res.ok) {
    const msg = data?.error || data?.detail || `Request failed (${res.status})`;
    const err = new Error(msg);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  baseUrl: API_BASE,
  health: () => request("/health"),

  // Admin auth
  adminLogin: (password) =>
    request("/admin/login", { method: "POST", body: { password } }),

  // Donor flow (sets X-Dev-Role: Donor)
  createDonation: (payload) =>
    request("/donations", { method: "POST", role: "Donor", body: payload }),
  getDonation: (donationId) =>
    request(`/donations/${encodeURIComponent(donationId)}`, { role: "Donor" }),
  addMoreToDonation: (donationId, addResources) =>
    request(`/donations/${encodeURIComponent(donationId)}`, {
      method: "PATCH",
      role: "Donor",
      body: { add_resources: addResources },
    }),

  // NGO flow (sets X-Dev-Role: NGO)
  listNgos: () => request("/ngos", { role: "NGO" }),
  createNgo: (payload) =>
    request("/ngos", { method: "POST", role: "NGO", body: payload }),
  createNgoRequests: (ngoId, resources) =>
    request(`/ngos/${encodeURIComponent(ngoId)}/requests`, {
      method: "POST",
      role: "NGO",
      body: { resources },
    }),
  checkNgoResponse: (name, address) =>
    request(
      `/ngos/response?name=${encodeURIComponent(name)}&address=${encodeURIComponent(address)}`,
      { role: "NGO" }
    ),

  // Admin flow (sets X-Dev-Role: Admin)
  adminOverview: () => request("/admin/overview", { role: "Admin" }),
  runWarehouseAllocation: (depthK) =>
    request("/allocation/warehouses", {
      method: "POST",
      role: "Admin",
      body: { depth_k: Number(depthK) },
    }),
  runResourceDistribution: (depthK) =>
    request("/allocation/distribute", {
      method: "POST",
      role: "Admin",
      body: { depth_k: Number(depthK) },
    }),
};
