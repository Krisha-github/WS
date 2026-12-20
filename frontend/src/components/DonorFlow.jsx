import { useEffect, useState } from "react";
import { api, SUPPORTED_STATES, formatResource, formatResourcesSummary } from "../api.js";
import ResourceSelector from "./ResourceSelector.jsx";

const EMPTY_RESOURCES = { blankets: 0, warm_clothes: 0, tarpaulin_sheets: 0 };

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

export function DonorMenuPage({ onNavigate }) {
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
        <span className="flow-section-pill">Donor Portal</span>
      </header>

      <main className="flow-center">
        <div className="choice-header">
          <p className="ws-eyebrow">Community Giving</p>
          <h1>Donor Portal</h1>
          <p className="muted">Start a new relief pledge or check an existing Donation ID.</p>
        </div>

        <div className="choice-grid">
          <button
            type="button"
            className="choice-card"
            onClick={() => onNavigate("/donor/new")}
          >
            <span className="choice-icon" aria-hidden="true">📦</span>
            <h2>New Donor</h2>
            <p>Pledge blankets, warm clothes, and tarpaulin sheets and receive your Donation ID.</p>
            <span className="choice-cta">Make a Pledge →</span>
          </button>

          <button
            type="button"
            className="choice-card"
            onClick={() => onNavigate("/donor/check")}
          >
            <span className="choice-icon choice-icon--indigo" aria-hidden="true">🔍</span>
            <h2>Check My Donation</h2>
            <p>Look up your Donation ID to see your assigned warehouse or donate more items.</p>
            <span className="choice-cta">Track Donation →</span>
          </button>
        </div>
      </main>
    </div>
  );
}

export function NewDonorPage({ onNavigate }) {
  const [form, setForm] = useState({
    collection_mode: "DROP_OFF",
    street: "",
    city: "Guwahati",
    state: "Assam",
    pincode: "781005",
  });
  const [resources, setResources] = useState({
    blankets: 10,
    warm_clothes: 0,
    tarpaulin_sheets: 0,
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState(null);
  const [copied, setCopied] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    const total = Object.values(resources).reduce((a, b) => a + Number(b || 0), 0);
    if (total <= 0) {
      setError("Please select at least one resource with a quantity greater than 0.");
      return;
    }

    setSubmitting(true);
    try {
      const result = await api.createDonation({
        collection_mode: form.collection_mode,
        resources,
        address: {
          street: form.street,
          city: form.city,
          state: form.state,
          pincode: form.pincode,
          country: "India",
        },
      });
      setCreated(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  function copyId() {
    if (!created?.donation_id) return;
    navigator.clipboard?.writeText(created.donation_id);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  }

  return (
    <div className="flow-shell">
      <div className="ws-aura ws-aura--indigo" aria-hidden="true" />
      <div className="ws-aura ws-aura--butter" aria-hidden="true" />
      <header className="flow-header">
        <div className="flow-header-left">
          <button type="button" className="btn-back" onClick={() => onNavigate("/donor")}>
            ← Donor
          </button>
          <BrandLogo />
        </div>
        <span className="flow-section-pill">New Donor Pledge</span>
      </header>

      <main className="flow-container form-wide">
        {created ? (
          <section className="card form-card success-card">
            <div className="success-icon" aria-hidden="true">💛</div>
            <h1>Thank you for your generosity!</h1>
            <p className="muted">
              Your donation pledge has been recorded. Save your Donation ID below to check
              your assigned warehouse or add more items later.
            </p>

            <div className="id-highlight">
              <span className="small muted">Your Donation ID</span>
              <div className="id-highlight-row">
                <strong className="mono">{created.donation_id}</strong>
                <button type="button" className="btn btn-sm" onClick={copyId}>
                  {copied ? "Copied!" : "Copy ID"}
                </button>
              </div>
            </div>

            <div className="detail-summary">
              <div>
                <span className="muted small">Pledged Items</span>
                <strong>{formatResourcesSummary(created.resources)}</strong>
              </div>
              <div>
                <span className="muted small">Collection Mode</span>
                <strong>{created.collection_mode === "PICKUP" ? "Pickup" : "Drop Off"}</strong>
              </div>
              <div>
                <span className="muted small">Address</span>
                <strong>{created.donor_address}</strong>
              </div>
            </div>

            <div className="btn-row">
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => onNavigate(`/donor/check?id=${encodeURIComponent(created.donation_id)}`)}
              >
                Check My Donation
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => {
                  setCreated(null);
                  setResources({ ...EMPTY_RESOURCES, blankets: 10 });
                  setForm((p) => ({ ...p, street: "" }));
                }}
              >
                Make Another Pledge
              </button>
            </div>
          </section>
        ) : (
          <section className="card form-card">
            <div className="card-header">
              <div>
                <p className="ws-eyebrow">Multi-Item Pledge</p>
                <h1>Pledge a Donation</h1>
                <p className="muted">Select one or more relief items and provide your location across Assam, Meghalaya, or Arunachal Pradesh.</p>
              </div>
            </div>

            {error && <div className="alert alert-error">{error}</div>}

            <form className="form" onSubmit={handleSubmit}>
              <div>
                <div className="field-heading">Select Resources &amp; Quantities</div>
                <ResourceSelector value={resources} onChange={setResources} prefix="donor-new" />
              </div>

              <div className="form-row-2">
                <label>
                  Collection Mode
                  <select
                    value={form.collection_mode}
                    onChange={(e) => setForm((p) => ({ ...p, collection_mode: e.target.value }))}
                  >
                    <option value="DROP_OFF">Drop Off</option>
                    <option value="PICKUP">Pickup</option>
                  </select>
                </label>
                <label>
                  Street / Locality
                  <input
                    type="text"
                    required
                    placeholder="e.g., Panbazar, GS Road"
                    value={form.street}
                    onChange={(e) => setForm((p) => ({ ...p, street: e.target.value }))}
                  />
                </label>
              </div>

              <div className="form-row">
                <label>
                  City
                  <input
                    type="text"
                    required
                    value={form.city}
                    onChange={(e) => setForm((p) => ({ ...p, city: e.target.value }))}
                  />
                </label>
                <label>
                  State
                  <select
                    value={form.state}
                    onChange={(e) => setForm((p) => ({ ...p, state: e.target.value }))}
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
                    value={form.pincode}
                    onChange={(e) => setForm((p) => ({ ...p, pincode: e.target.value }))}
                  />
                </label>
              </div>

              <button type="submit" className="btn btn-primary btn-lg" disabled={submitting}>
                {submitting ? "Submitting Pledge…" : "Pledge Donation"}
              </button>
            </form>
          </section>
        )}
      </main>
    </div>
  );
}

export function CheckDonationPage({ onNavigate, initialId = "" }) {
  const [donationId, setDonationId] = useState(initialId);
  const [donation, setDonation] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [showDonateMore, setShowDonateMore] = useState(false);
  const [extraResources, setExtraResources] = useState({ ...EMPTY_RESOURCES });
  const [updating, setUpdating] = useState(false);
  const [notice, setNotice] = useState("");

  async function lookup(idToCheck) {
    const trimmed = (idToCheck ?? donationId).trim();
    if (!trimmed) {
      setError("Please enter your Donation ID.");
      return;
    }
    setLoading(true);
    setError("");
    setNotice("");
    try {
      const data = await api.getDonation(trimmed);
      setDonation(data);
    } catch (err) {
      setDonation(null);
      setError(err.status === 404 ? `Donation "${trimmed}" was not found.` : err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (initialId) {
      setDonationId(initialId);
      lookup(initialId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialId]);

  async function handleDonateMore(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    const total = Object.values(extraResources).reduce((a, b) => a + Number(b || 0), 0);
    if (total <= 0) {
      setError("Enter a positive quantity for at least one item to add.");
      return;
    }
    setUpdating(true);
    try {
      const updated = await api.addMoreToDonation(donation.donation_id, extraResources);
      setDonation(updated);
      setExtraResources({ ...EMPTY_RESOURCES });
      setShowDonateMore(false);
      setNotice("Thank you! Your additional items have been added to this donation.");
    } catch (err) {
      setError(err.message);
    } finally {
      setUpdating(false);
    }
  }

  return (
    <div className="flow-shell">
      <div className="ws-aura ws-aura--indigo" aria-hidden="true" />
      <div className="ws-aura ws-aura--butter" aria-hidden="true" />
      <header className="flow-header">
        <div className="flow-header-left">
          <button type="button" className="btn-back" onClick={() => onNavigate("/donor")}>
            ← Donor
          </button>
          <BrandLogo />
        </div>
        <span className="flow-section-pill">Check My Donation</span>
      </header>

      <main className="flow-container form-wide">
        <section className="card form-card">
          <div className="card-header">
            <div>
              <h1>Check My Donation</h1>
              <p className="muted">Enter your Donation ID to view warehouse assignment and add more items.</p>
            </div>
          </div>

          <form
            className="lookup-bar"
            onSubmit={(e) => {
              e.preventDefault();
              lookup();
            }}
          >
            <input
              type="text"
              placeholder="e.g., DON-SEED-001"
              value={donationId}
              onChange={(e) => setDonationId(e.target.value)}
            />
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? "Checking…" : "Check Status"}
            </button>
          </form>

          {error && <div className="alert alert-error">{error}</div>}
          {notice && <div className="alert alert-success">{notice}</div>}
        </section>

        {donation && (
          <section className="card stack-md">
            <div className="thank-you-banner">
              <span aria-hidden="true">💛</span>
              <div>
                <strong>Thank you for your contribution!</strong>
                <div className="small">
                  Donation <span className="mono">{donation.donation_id}</span> is currently{" "}
                  <span className="badge badge-pledged">{donation.status}</span>.
                </div>
              </div>
            </div>

            <div className="info-grid-2">
              <div className="info-tile">
                <span className="muted small">Warehouse Assigned</span>
                {donation.assigned_warehouse_address ? (
                  <>
                    <strong>{donation.assigned_warehouse_name || donation.assigned_warehouse_id}</strong>
                    <div className="small">{donation.assigned_warehouse_address}</div>
                  </>
                ) : (
                  <strong className="pending-text">Pending warehouse allocation</strong>
                )}
              </div>

              <div className="info-tile">
                <span className="muted small">Your Location</span>
                <strong>{donation.collection_mode === "PICKUP" ? "Pickup" : "Drop Off"}</strong>
                <div className="small">{donation.donor_address}</div>
              </div>
            </div>

            <div>
              <div className="field-heading">Total Items Pledged</div>
              <div className="chip-row">
                {["blankets", "warm_clothes", "tarpaulin_sheets"].map((r) => (
                  <span key={r} className="chip chip-lg">
                    {formatResource(r)}: <strong>{donation.resources?.[r] ?? 0}</strong>
                  </span>
                ))}
              </div>
            </div>

            {!showDonateMore ? (
              <div>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => setShowDonateMore(true)}
                >
                  + Donate More
                </button>
              </div>
            ) : (
              <form className="donate-more-box form" onSubmit={handleDonateMore}>
                <div className="field-heading">Add More Resources to {donation.donation_id}</div>
                <ResourceSelector
                  value={extraResources}
                  onChange={setExtraResources}
                  prefix="donate-more"
                />
                <div className="btn-row">
                  <button type="submit" className="btn btn-primary" disabled={updating}>
                    {updating ? "Updating…" : "Confirm Additional Items"}
                  </button>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => setShowDonateMore(false)}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
