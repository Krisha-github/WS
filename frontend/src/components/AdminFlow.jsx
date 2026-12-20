import { useCallback, useEffect, useState } from "react";
import { api, RESOURCES, formatDistance, formatResource } from "../api.js";
import RegionalWeatherMap from "./RegionalWeatherMap.jsx";

function BrandLogo() {
  return (
    <div className="ws-brand">
      <span className="ws-brand__mark" aria-hidden="true">
        <svg viewBox="0 0 32 32" fill="none">
          <path d="M5 10.5 16 5l11 5.5v13L16 29 5 23.5v-13Z" />
          <path d="M5.5 11 16 16l10.5-5M16 16v12" />
        </svg>
      </span>
      <span>Warm Share</span>
    </div>
  );
}

export function AdminGatePage({ onNavigate, onAuthenticated }) {
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await api.adminLogin(password);
      sessionStorage.setItem("warmshare_admin_auth", "1");
      onAuthenticated();
    } catch (err) {
      setError(err.message || "Invalid password");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flow-shell">
      <div className="ws-aura ws-aura--indigo" aria-hidden="true" />
      <div className="ws-aura ws-aura--butter" aria-hidden="true" />
      <header className="flow-header">
        <div className="flow-header-left">
          <button type="button" className="btn-back" onClick={() => onNavigate("/")}>
            ← Home
          </button>
          <BrandLogo />
        </div>
        <span className="flow-section-pill">Admin Access</span>
      </header>

      <main className="flow-center">
        <section className="card gate-card">
          <div className="gate-icon" aria-hidden="true">🔐</div>
          <div>
            <p className="ws-eyebrow">Protected Console</p>
            <h1>Admin Sign In</h1>
          </div>
          <p className="muted">Enter the administrator password to open the allocation command dashboard.</p>

          {error && <div className="alert alert-error" style={{ width: "100%" }}>{error}</div>}

          <form className="form" onSubmit={handleSubmit}>
            <label>
              Admin Password
              <input
                type="password"
                required
                autoFocus
                placeholder="Enter admin password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
            <button type="submit" className="btn btn-primary btn-lg" disabled={loading}>
              {loading ? "Verifying…" : "Unlock Dashboard →"}
            </button>
          </form>
        </section>
      </main>
    </div>
  );
}

export function AdminDashboardPage({ onNavigate, onLogout }) {
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState(null);

  const [whDepthK, setWhDepthK] = useState(5);
  const [distDepthK, setDistDepthK] = useState(5);
  const [runningWh, setRunningWh] = useState(false);
  const [runningDist, setRunningDist] = useState(false);

  const [whResult, setWhResult] = useState(null);
  const [distResult, setDistResult] = useState(null);

  const loadOverview = useCallback(async () => {
    try {
      const data = await api.adminOverview();
      setOverview(data);
      if (data.latest_warehouse_allocation) {
        setWhResult(data.latest_warehouse_allocation);
        setWhDepthK(data.latest_warehouse_allocation.depth_k ?? 3);
      }
      if (data.latest_distribution) {
        setDistResult(data.latest_distribution);
      }
    } catch (err) {
      setToast({ type: "error", message: err.message });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  async function handleWarehouseAllocation() {
    setRunningWh(true);
    setToast(null);
    try {
      const res = await api.runWarehouseAllocation(whDepthK);
      setWhResult(res);
      setToast({
        type: "success",
        message: `Warehouse Allocation complete (k=${res.depth_k}): ${res.assigned_count} assigned, ${res.unassigned_count} unassigned.`,
      });
      await loadOverview();
    } catch (err) {
      setToast({ type: "error", message: err.message });
    } finally {
      setRunningWh(false);
    }
  }

  async function handleResourceDistribution() {
    setRunningDist(true);
    setToast(null);
    try {
      const res = await api.runResourceDistribution(distDepthK);
      setDistResult(res);
      setToast({
        type: "success",
        message: `Distribution complete (k=${res.depth_k}): ${res.summary.total_units_allocated} units allocated to ${res.summary.total_ngos_helped} NGO(s).`,
      });
      await loadOverview();
    } catch (err) {
      setToast({ type: "error", message: err.message });
    } finally {
      setRunningDist(false);
    }
  }

  const donations = overview?.donations || [];
  const ngos = overview?.ngos || [];
  const warehouses = overview?.warehouses || [];
  const regionalWeather = overview?.regional_weather || [];

  return (
    <div className="flow-shell">
      <div className="ws-aura ws-aura--indigo" aria-hidden="true" />
      <div className="ws-aura ws-aura--butter" aria-hidden="true" />
      <header className="flow-header">
        <div className="flow-header-left">
          <button type="button" className="btn-back" onClick={() => onNavigate("/")}>
            ← Home
          </button>
          <BrandLogo />
          <span className="flow-section-pill">Admin Dashboard</span>
        </div>
        <div className="btn-row">
          <button type="button" className="btn btn-sm" onClick={loadOverview}>
            Refresh
          </button>
          <button type="button" className="btn btn-sm btn-indigo" onClick={onLogout}>
            Sign Out
          </button>
        </div>
      </header>

      <main className="flow-container">
        {toast && <div className={`alert alert-${toast.type}`}>{toast.message}</div>}

        {loading && !overview ? (
          <div className="card empty-state">Loading dashboard &amp; live Open-Meteo weather…</div>
        ) : (
          <div className="stack-lg">
            {/* Top Row: Full-width 4 Summary KPI Cards */}
            <section className="stat-grid stat-grid--4">
              <div className="stat-card">
                <span className="stat-label">Warehouses</span>
                <strong className="stat-value">{warehouses.length}</strong>
              </div>
              <div className="stat-card">
                <span className="stat-label">Donations</span>
                <strong className="stat-value">{donations.length}</strong>
              </div>
              <div className="stat-card">
                <span className="stat-label">NGOs</span>
                <strong className="stat-value">{ngos.length}</strong>
              </div>
              <div className="stat-card">
                <span className="stat-label">Open Requests</span>
                <strong className="stat-value">
                  {(overview?.requests || []).filter((r) => r.status === "OPEN").length}
                </strong>
              </div>
            </section>

            {/* Middle Row: Donation Data & NGO Data Side-by-Side, Fixed-Height Scrollable */}
            <div className="admin-data-row">
              <section className="card data-box-card">
                <div className="card-header">
                  <div>
                    <h2>Donation Data ({donations.length})</h2>
                  </div>
                </div>
                <div className="table-scroll-box">
                  <table>
                    <thead>
                      <tr>
                        <th>Donation ID</th>
                        <th>Address</th>
                        <th>Blankets</th>
                        <th>Warm Clothes</th>
                        <th>Tarpaulin</th>
                        <th>Warehouse</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {donations.map((d) => (
                        <tr key={d.donation_id}>
                          <td className="mono small">{d.donation_id}</td>
                          <td className="small">{d.donor_address}</td>
                          <td>{d.resources?.blankets ?? 0}</td>
                          <td>{d.resources?.warm_clothes ?? 0}</td>
                          <td>{d.resources?.tarpaulin_sheets ?? 0}</td>
                          <td className="mono small">
                            {d.assigned_warehouse_id || <span className="muted">Pending</span>}
                          </td>
                          <td>
                            <span className={`badge badge-${(d.status || "").toLowerCase()}`}>
                              {d.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              <section className="card data-box-card">
                <div className="card-header">
                  <div>
                    <h2>NGO Data ({ngos.length})</h2>
                  </div>
                </div>
                <div className="table-scroll-box">
                  <table>
                    <thead>
                      <tr>
                        <th>NGO ID</th>
                        <th>Name</th>
                        <th>Min Temp</th>
                        <th>Priority Factor</th>
                        <th>Alert</th>
                      </tr>
                    </thead>
                    <tbody>
                      {ngos.map((n) => (
                        <tr key={n.ngo_id}>
                          <td className="mono small">{n.ngo_id}</td>
                          <td>
                            <strong>{n.name}</strong>
                            <div className="muted small">{n.city || n.address?.split(",")[0]}</div>
                          </td>
                          <td className="mono">
                            {n.min_temp_c != null ? `${n.min_temp_c} °C` : "—"}
                          </td>
                          <td className="mono">
                            {n.priority_factor != null ? (
                              <strong>{Number(n.priority_factor).toFixed(4)}</strong>
                            ) : (
                              "—"
                            )}
                          </td>
                          <td>
                            {n.alert_level ? (
                              <span className={`badge badge-alert-${n.alert_level.toLowerCase()}`}>
                                {n.alert_level}
                              </span>
                            ) : (
                              <span className="muted small">—</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </div>

            {/* Regional Weather Map (natural flow, standalone balanced card) */}
            <RegionalWeatherMap cities={regionalWeather} />

            {/* Step 1: Warehouse Allocation (full-width card with fixed-height scrollable results) */}
            <section className="card step-card data-box-card">
                <div className="card-header">
                  <div>
                    <span className="step-pill">Step 1</span>
                    <h2>Warehouse Allocation (Donor → Warehouse)</h2>
                    <p className="muted">
                      Assigns pledged Donor IDs to the nearest warehouse within H3 (Res 5) ring depth <code>k</code>.
                    </p>
                  </div>
                  <div className="run-controls">
                    <label className="compact-label">
                      Depth k
                      <input
                        type="number"
                        min="0"
                        max="15"
                        value={whDepthK}
                        onChange={(e) => setWhDepthK(e.target.value)}
                      />
                    </label>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={handleWarehouseAllocation}
                      disabled={runningWh}
                    >
                      {runningWh ? "Allocating…" : "Warehouse Allocation"}
                    </button>
                  </div>
                </div>

                {whResult && (
                  <div className="stack-md">
                    <div className="table-scroll-box table-scroll-box--results table-scroll-box--wide">
                      <table>
                        <thead>
                          <tr>
                            <th>Warehouse</th>
                            <th>Associated Donor IDs</th>
                            <th>Total Blankets</th>
                            <th>Total Warm Clothes</th>
                            <th>Total Tarpaulin</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(whResult.warehouses || []).map((w) => (
                            <tr key={w.warehouse_id}>
                              <td>
                                <strong>{w.name}</strong>
                                <div className="mono muted small">{w.warehouse_id}</div>
                              </td>
                              <td>
                                {w.donor_ids?.length ? (
                                  <div className="chip-row">
                                    {w.donor_ids.map((did) => (
                                      <span key={did} className="chip mono">{did}</span>
                                    ))}
                                  </div>
                                ) : (
                                  <span className="muted small">None</span>
                                )}
                              </td>
                              <td>
                                <strong>{w.total_available?.blankets ?? 0}</strong>
                                <div className="muted small">
                                  ({w.base_available?.blankets ?? 0} + {w.donated_incoming?.blankets ?? 0})
                                </div>
                              </td>
                              <td>
                                <strong>{w.total_available?.warm_clothes ?? 0}</strong>
                                <div className="muted small">
                                  ({w.base_available?.warm_clothes ?? 0} + {w.donated_incoming?.warm_clothes ?? 0})
                                </div>
                              </td>
                              <td>
                                <strong>{w.total_available?.tarpaulin_sheets ?? 0}</strong>
                                <div className="muted small">
                                  ({w.base_available?.tarpaulin_sheets ?? 0} + {w.donated_incoming?.tarpaulin_sheets ?? 0})
                                </div>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    {(whResult.unassigned_donors || []).length > 0 ? (
                      <div className="unmet-box">
                        <strong>
                          Unassigned Donor IDs ({whResult.unassigned_donors.length}) — increase Depth k and re-run:
                        </strong>
                        <div className="chip-row">
                          {whResult.unassigned_donors.map((u) => (
                            <span key={u.donation_id} className="chip chip-warn mono">
                              {u.donation_id} ({u.donor_address?.split(",")[0]})
                            </span>
                          ))}
                        </div>
                      </div>
                    ) : (
                      <div className="alert alert-success">All donors are assigned to a warehouse!</div>
                    )}
                  </div>
                )}
            </section>

            {/* Step 2: Resource Distribution */}
            <section className="card step-card data-box-card">
              <div className="card-header">
                <div>
                  <span className="step-pill">Step 2</span>
                    <h2>Resource Distribution (Warehouse → NGO)</h2>
                    <p className="muted">
                      Runs min-cost flow optimization with dynamic penalty <code>B = floor(d_max / P_min) + 1</code>{" "}
                      and H3 (Res 5) search depth <code>k</code>.
                    </p>
                  </div>
                  <div className="run-controls">
                    <label className="compact-label">
                      Depth k
                      <input
                        type="number"
                        min="0"
                        max="15"
                        value={distDepthK}
                        onChange={(e) => setDistDepthK(e.target.value)}
                      />
                    </label>
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={handleResourceDistribution}
                    disabled={runningDist}
                  >
                    {runningDist ? "Distributing…" : "Resource Distribution"}
                  </button>
                </div>
              </div>

              {distResult && (
                <div className="stack-md">
                  <div className="table-scroll-box table-scroll-box--results table-scroll-box--wide">
                    <table>
                      <thead>
                        <tr>
                          <th>NGO</th>
                          <th>Warehouse</th>
                          <th>Resource</th>
                          <th>Received</th>
                          <th>Unmet Demand</th>
                          <th>Distance</th>
                          <th>Priority</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(distResult.ngo_mappings || []).map((m, idx) => (
                          <tr key={`${m.ngo_id}-${m.resource}-${idx}`}>
                            <td>
                              <strong>{m.ngo_name}</strong>
                              <div className="mono muted small">{m.ngo_id}</div>
                            </td>
                            <td>
                              {m.warehouse_id ? (
                                <>
                                  <strong>{m.warehouse_name}</strong>
                                  <div className="mono muted small">{m.warehouse_id}</div>
                                </>
                              ) : (
                                <span className="badge badge-alert-high">
                                  {m.manual_review ? "Out of Range" : "Unassigned"}
                                </span>
                              )}
                            </td>
                            <td>{formatResource(m.resource)}</td>
                            <td className="text-emerald">
                              <strong>{m.allocated_quantity}</strong>
                            </td>
                            <td className={m.unmet_quantity > 0 ? "text-amber" : ""}>
                              <strong>{m.unmet_quantity}</strong>
                            </td>
                            <td>{formatDistance(m.road_distance_meters)}</td>
                            <td className="mono">
                              {m.priority_score != null ? Number(m.priority_score).toFixed(4) : "—"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {/* Final Impact Summary */}
                  <div className="impact-summary">
                    <h3>Distribution Summary</h3>
                    <div className="stat-grid">
                      <div className="stat-card">
                        <span className="stat-label">NGOs Helped</span>
                        <strong className="stat-value text-emerald">
                          {distResult.summary?.total_ngos_helped ?? 0}
                        </strong>
                      </div>
                      <div className="stat-card">
                        <span className="stat-label">Total Units Allocated</span>
                        <strong className="stat-value text-emerald">
                          {distResult.summary?.total_units_allocated ?? 0}
                        </strong>
                      </div>
                      <div className="stat-card">
                        <span className="stat-label">Total Unmet Demand</span>
                        <strong className="stat-value text-amber">
                          {distResult.summary?.total_units_unmet ?? 0}
                        </strong>
                      </div>
                      {RESOURCES.map((r) => {
                        const s = distResult.summary?.by_resource?.[r.value] || { allocated: 0, unmet: 0 };
                        return (
                          <div key={r.value} className="stat-card">
                            <span className="stat-label">{r.label}</span>
                            <strong className="stat-value">{s.allocated}</strong>
                            <span className="muted small">{s.unmet} unmet</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </div>
              )}
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
