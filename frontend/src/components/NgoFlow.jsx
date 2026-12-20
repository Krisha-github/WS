import { useEffect, useState } from "react";
import { api, SUPPORTED_STATES, formatResource } from "../api.js";
import ResourceSelector from "./ResourceSelector.jsx";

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

export function NgoMenuPage({ onNavigate }) {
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
        <span className="flow-section-pill">NGO Portal</span>
      </header>

      <main className="flow-center">
        <div className="choice-header">
          <p className="ws-eyebrow">Relief Partners</p>
          <h1>NGO Portal</h1>
          <p className="muted">Check your allocation response or submit a new relief request.</p>
        </div>

        <div className="choice-grid">
          <button
            type="button"
            className="choice-card"
            onClick={() => onNavigate("/ngo/check")}
          >
            <span className="choice-icon choice-icon--indigo" aria-hidden="true">📋</span>
            <h2>Check Response</h2>
            <p>View how many supplies were allocated to your NGO and any unmet demand.</p>
            <span className="choice-cta">Check Status →</span>
          </button>

          <button
            type="button"
            className="choice-card"
            onClick={() => onNavigate("/ngo/request")}
          >
            <span className="choice-icon" aria-hidden="true">📝</span>
            <h2>Request</h2>
            <p>Register your NGO profile and submit a multi-resource relief request.</p>
            <span className="choice-cta">Submit Request →</span>
          </button>
        </div>
      </main>
    </div>
  );
}

export function NgoCheckResponsePage({ onNavigate }) {
  const [name, setName] = useState("");
  const [address, setAddress] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const data = await api.checkNgoResponse(name, address);
      setResult(data);
    } catch (err) {
      setError(err.message);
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
          <button type="button" className="btn-back" onClick={() => onNavigate("/ngo")}>
            ← NGO
          </button>
          <BrandLogo />
        </div>
        <span className="flow-section-pill">Check Response</span>
      </header>

      <main className="flow-container form-wide">
        <section className="card form-card">
          <div className="card-header">
            <div>
              <p className="ws-eyebrow">Allocation Lookup</p>
              <h1>Check Allocation Response</h1>
              <p className="muted">Enter your registered NGO name and address to check your latest allocation status.</p>
            </div>
          </div>

          {error && <div className="alert alert-error">{error}</div>}

          <form className="form" onSubmit={handleSubmit}>
            <label>
              NGO Name
              <input
                type="text"
                required
                placeholder="e.g., Dispur Shelter Trust"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </label>
            <label>
              Address
              <input
                type="text"
                required
                placeholder="e.g., Guwahati, Assam"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
              />
            </label>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? "Checking…" : "Check Response"}
            </button>
          </form>
        </section>

        {result && !result.found && (
          <section className="card notice-card">
            <h2>NGO Not Registered</h2>
            <p className="muted">{result.message}</p>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => onNavigate("/ngo/request")}
            >
              Register Your NGO →
            </button>
          </section>
        )}

        {result && result.found && !result.has_allocation && (
          <section className="card notice-card">
            <h2>No allocation yet.</h2>
            <p className="muted">
              <strong>{result.ngo.name}</strong> ({result.ngo.address}) is registered in our system,
              and no distribution batch has allocated supplies yet.
            </p>
          </section>
        )}

        {result && result.found && result.has_allocation && (
          <section className="card stack-md">
            <div className="card-header">
              <div>
                <h2>Allocation Response — {result.ngo.name}</h2>
                <p className="muted">
                  Batch <span className="mono">{result.batch_id}</span> · {result.ngo.address}
                </p>
              </div>
              <span className="badge badge-approved">{result.batch_status}</span>
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Resource</th>
                    <th>Allocated</th>
                    <th>Unmet Demand</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(result.per_resource || {}).map(([res, stats]) => (
                    <tr key={res}>
                      <td>
                        <strong>{formatResource(res)}</strong>
                      </td>
                      <td className="text-emerald">
                        <strong>{stats.allocated}</strong>
                      </td>
                      <td className={stats.unmet > 0 ? "text-amber" : ""}>
                        <strong>{stats.unmet}</strong>
                      </td>
                      <td>
                        {stats.unmet === 0 ? (
                          <span className="badge badge-approved">Fulfilled</span>
                        ) : stats.allocated > 0 ? (
                          <span className="badge badge-pledged">Partially Fulfilled</span>
                        ) : (
                          <span className="badge badge-alert-high">
                            {stats.manual_review ? "Manual Review" : "Unmet"}
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {(result.allocated || []).length > 0 && (
              <div className="info-tile">
                <span className="muted small">Dispatching Warehouse(s)</span>
                {result.allocated.map((a, idx) => (
                  <div key={idx} className="small">
                    <strong>{formatResource(a.resource)}</strong> ({a.allocated_quantity} units) from{" "}
                    <strong>{a.warehouse_name}</strong> — {a.warehouse_address}
                  </div>
                ))}
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  );
}

export function NgoRequestPage({ onNavigate }) {
  const [ngos, setNgos] = useState([]);
  const [loadingList, setLoadingList] = useState(true);
  const [toast, setToast] = useState(null);

  const [ngoForm, setNgoForm] = useState({
    name: "",
    street: "",
    city: "Shillong",
    state: "Meghalaya",
    pincode: "793001",
    contact: "",
  });
  const [selectedNgoId, setSelectedNgoId] = useState("");
  const [resources, setResources] = useState({
    blankets: 25,
    warm_clothes: 0,
    tarpaulin_sheets: 0,
  });
  const [busyNgo, setBusyNgo] = useState(false);
  const [busyReq, setBusyReq] = useState(false);

  async function loadNgos() {
    try {
      const data = await api.listNgos();
      const list = data.ngos || [];
      setNgos(list);
      setSelectedNgoId((prev) => prev || list[0]?.ngo_id || "");
    } catch (err) {
      setToast({ type: "error", message: err.message });
    } finally {
      setLoadingList(false);
    }
  }

  useEffect(() => {
    loadNgos();
  }, []);

  async function handleRegisterNgo(e) {
    e.preventDefault();
    setBusyNgo(true);
    setToast(null);
    try {
      const created = await api.createNgo({
        name: ngoForm.name,
        contact: ngoForm.contact,
        address: {
          street: ngoForm.street,
          city: ngoForm.city,
          state: ngoForm.state,
          pincode: ngoForm.pincode,
          country: "India",
        },
      });
      setToast({ type: "success", message: `Registered NGO ${created.name} (${created.ngo_id}).` });
      setNgoForm((p) => ({ ...p, name: "", street: "", contact: "" }));
      await loadNgos();
      setSelectedNgoId(created.ngo_id);
    } catch (err) {
      setToast({ type: "error", message: err.message });
    } finally {
      setBusyNgo(false);
    }
  }

  async function handleSubmitRequest(e) {
    e.preventDefault();
    setToast(null);
    if (!selectedNgoId) {
      setToast({ type: "error", message: "Please select a registered NGO." });
      return;
    }
    const total = Object.values(resources).reduce((a, b) => a + Number(b || 0), 0);
    if (total <= 0) {
      setToast({ type: "error", message: "Please enter a quantity greater than 0 for at least one resource." });
      return;
    }
    setBusyReq(true);
    try {
      const res = await api.createNgoRequests(selectedNgoId, resources);
      setToast({
        type: "success",
        message: `Submitted ${res.requests?.length || 1} resource request(s) for ${selectedNgoId}.`,
      });
      setResources({ blankets: 0, warm_clothes: 0, tarpaulin_sheets: 0 });
    } catch (err) {
      setToast({ type: "error", message: err.message });
    } finally {
      setBusyReq(false);
    }
  }

  return (
    <div className="flow-shell">
      <div className="ws-aura ws-aura--indigo" aria-hidden="true" />
      <div className="ws-aura ws-aura--butter" aria-hidden="true" />
      <header className="flow-header">
        <div className="flow-header-left">
          <button type="button" className="btn-back" onClick={() => onNavigate("/ngo")}>
            ← NGO
          </button>
          <BrandLogo />
        </div>
        <span className="flow-section-pill">Register &amp; Request</span>
      </header>

      <main className="flow-container">
        {toast && (
          <div className={`alert alert-${toast.type}`}>
            {toast.message}
          </div>
        )}

        <div className="grid-2">
          <section className="card">
            <div className="card-header">
              <div>
                <h2>Register NGO Profile</h2>
                <p className="muted">Add your organization with delivery coordinates.</p>
              </div>
            </div>
            <form className="form" onSubmit={handleRegisterNgo}>
              <label>
                NGO Name
                <input
                  type="text"
                  required
                  placeholder="e.g., Mawsynram Relief Trust"
                  value={ngoForm.name}
                  onChange={(e) => setNgoForm((p) => ({ ...p, name: e.target.value }))}
                />
              </label>
              <label>
                Street / Locality
                <input
                  type="text"
                  required
                  placeholder="e.g., Police Bazar"
                  value={ngoForm.street}
                  onChange={(e) => setNgoForm((p) => ({ ...p, street: e.target.value }))}
                />
              </label>
              <div className="form-row">
                <label>
                  City
                  <input
                    type="text"
                    required
                    value={ngoForm.city}
                    onChange={(e) => setNgoForm((p) => ({ ...p, city: e.target.value }))}
                  />
                </label>
                <label>
                  State
                  <select
                    value={ngoForm.state}
                    onChange={(e) => setNgoForm((p) => ({ ...p, state: e.target.value }))}
                  >
                    {SUPPORTED_STATES.map((st) => (
                      <option key={st} value={st}>{st}</option>
                    ))}
                  </select>
                </label>
                <label>
                  Pincode
                  <input
                    type="text"
                    value={ngoForm.pincode}
                    onChange={(e) => setNgoForm((p) => ({ ...p, pincode: e.target.value }))}
                  />
                </label>
              </div>
              <label>
                Contact
                <input
                  type="text"
                  placeholder="+91-..."
                  value={ngoForm.contact}
                  onChange={(e) => setNgoForm((p) => ({ ...p, contact: e.target.value }))}
                />
              </label>
              <button type="submit" className="btn btn-primary" disabled={busyNgo}>
                {busyNgo ? "Registering…" : "Register NGO"}
              </button>
            </form>
          </section>

          <section className="card">
            <div className="card-header">
              <div>
                <h2>Submit Resource Request</h2>
                <p className="muted">Select your NGO and choose quantities for all needed items.</p>
              </div>
            </div>
            <form className="form" onSubmit={handleSubmitRequest}>
              <label>
                Registered NGO
                <select
                  value={selectedNgoId}
                  onChange={(e) => setSelectedNgoId(e.target.value)}
                >
                  {ngos.map((n) => (
                    <option key={n.ngo_id} value={n.ngo_id}>
                      {n.name} ({n.ngo_id})
                    </option>
                  ))}
                </select>
              </label>

              <div>
                <div className="field-heading">Resources Needed</div>
                <ResourceSelector value={resources} onChange={setResources} prefix="ngo-req" />
              </div>

              <button type="submit" className="btn btn-primary" disabled={busyReq || !selectedNgoId}>
                {busyReq ? "Submitting…" : "Submit Request"}
              </button>
            </form>
          </section>
        </div>

        <section className="card">
          <div className="card-header">
            <div>
              <h2>Registered NGOs ({ngos.length})</h2>
            </div>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Address</th>
                  <th>Coords</th>
                </tr>
              </thead>
              <tbody>
                {loadingList ? (
                  <tr>
                    <td colSpan="4" className="empty-cell">Loading NGOs…</td>
                  </tr>
                ) : ngos.length === 0 ? (
                  <tr>
                    <td colSpan="4" className="empty-cell">No NGOs registered yet.</td>
                  </tr>
                ) : (
                  ngos.map((n) => (
                    <tr key={n.ngo_id}>
                      <td className="mono">{n.ngo_id}</td>
                      <td><strong>{n.name}</strong></td>
                      <td>{n.address}</td>
                      <td className="mono small">
                        {n.latitude?.toFixed(4)}, {n.longitude?.toFixed(4)}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </div>
  );
}
