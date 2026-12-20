function BlanketArt() {
  return (
    <svg viewBox="0 0 220 170" fill="none" aria-hidden="true">
      <path d="M37 38a13 13 0 0 1 13-13h120a13 13 0 0 1 13 13v103H37V38Z" fill="var(--indigo-100)" stroke="var(--indigo-700)" strokeWidth="3" />
      <path d="M39 61h142M39 87h142M39 113h142" stroke="var(--indigo-500)" strokeWidth="3" />
      <path d="M68 27v113M150 27v113" stroke="var(--indigo-300)" strokeWidth="2" />
      <path d="m43 145-8 12m20-12-8 12m22-12-8 12m22-12-8 12m22-12-8 12m22-12-8 12m22-12-8 12m22-12-8 12m22-12-8 12" stroke="var(--indigo-700)" strokeWidth="2" strokeLinecap="round" />
      <path d="M168 24c-7-10-19-2-12 5l12 11 12-11c7-7-5-15-12-5Z" fill="var(--butter-400)" stroke="var(--indigo-800)" strokeWidth="2" />
    </svg>
  );
}

function JacketArt() {
  return (
    <svg viewBox="0 0 170 190" fill="none" aria-hidden="true">
      <path d="m53 24-37 23v37h27v82h84V84h27V47l-37-23-32 17-32-17Z" fill="var(--butter-300)" stroke="var(--indigo-800)" strokeWidth="3" strokeLinejoin="round" />
      <path d="m53 24 32 37 32-37M85 61v105M43 91h28M99 91h28" stroke="var(--indigo-700)" strokeWidth="3" strokeLinecap="round" />
      <path d="M72 54h26l-13 18-13-18Z" fill="var(--ivory-50)" stroke="var(--indigo-700)" strokeWidth="2" />
      <circle cx="92" cy="88" r="2.5" fill="var(--indigo-900)" />
      <circle cx="92" cy="112" r="2.5" fill="var(--indigo-900)" />
      <circle cx="92" cy="136" r="2.5" fill="var(--indigo-900)" />
    </svg>
  );
}

function TarpArt() {
  return (
    <svg viewBox="0 0 190 150" fill="none" aria-hidden="true">
      <path d="m23 49 23-28h98l23 28v79H23V49Z" fill="var(--indigo-100)" stroke="var(--indigo-700)" strokeWidth="3" strokeLinejoin="round" />
      <path d="M23 49h144M46 21v107m98-107v107M95 49v79" stroke="var(--indigo-500)" strokeWidth="2.5" strokeDasharray="7 5" />
      <path d="M65 74c0-7 6-13 13-13s13 6 13 13-13 22-13 22-13-15-13-22Z" fill="var(--butter-400)" stroke="var(--indigo-800)" strokeWidth="2" />
      <circle cx="78" cy="74" r="4" fill="var(--indigo-800)" />
      <path d="M115 73c0-6 5-11 11-11s11 5 11 11-11 18-11 18-11-12-11-18Z" fill="var(--butter-300)" stroke="var(--indigo-800)" strokeWidth="2" />
      <circle cx="126" cy="73" r="3" fill="var(--indigo-800)" />
    </svg>
  );
}

export default function LandingPage({ onNavigate }) {
  return (
    <div className="ws-landing">
      <div className="ws-aura ws-aura--indigo" aria-hidden="true" />
      <div className="ws-aura ws-aura--butter" aria-hidden="true" />

      <header className="ws-landing-nav">
        <div className="ws-brand">
          <span className="ws-brand__mark" aria-hidden="true">
            <svg viewBox="0 0 32 32" fill="none">
              <path d="M5 10.5 16 5l11 5.5v13L16 29 5 23.5v-13Z" />
              <path d="M5.5 11 16 16l10.5-5M16 16v12" />
            </svg>
          </span>
          <span>Warm Share</span>
        </div>
        <span className="ws-landing-nav__tag">Assam · Meghalaya · Arunachal Pradesh</span>
      </header>

      <section className="ws-hero">
        <div className="ws-hero__copy">
          <p className="ws-eyebrow">Northeast Relief Network</p>
          <h1>
            <span className="ws-hero__highlight">Warm</span> Share
            <br />
            for winter <span className="ws-hero__highlight">care.</span>
          </h1>
          <p className="ws-hero__desc">
            Routing blankets, warm clothes, and tarpaulin sheets from community donors
            to frontline NGOs across Assam, Meghalaya, and Arunachal Pradesh using live
            weather forecasts and shortest-path allocation.
          </p>
          <div className="ws-hero__assurance">
            <span className="ws-assurance-dot" aria-hidden="true">✓</span>
            <span>Choose a portal below to get started.</span>
          </div>
        </div>

        <div className="ws-hero-art" aria-hidden="true">
          <div className="ws-hero-art__halo" />
          <div className="ws-float-card ws-float-card--blanket">
            <BlanketArt />
            <span>Blankets</span>
          </div>
          <div className="ws-float-card ws-float-card--jacket">
            <JacketArt />
            <span>Warm Clothes</span>
          </div>
          <div className="ws-float-card ws-float-card--tarp">
            <TarpArt />
            <span>Tarpaulin</span>
          </div>
          <span className="ws-spark ws-spark--1">✦</span>
          <span className="ws-spark ws-spark--2">✳</span>
        </div>
      </section>

      <section className="ws-portal-section" aria-label="Choose your role">
        <div className="ws-portal-grid">
          <button
            type="button"
            className="ws-portal-card ws-portal-card--butter"
            onClick={() => onNavigate("/donor")}
          >
            <span className="ws-portal-card__icon" aria-hidden="true">🤲</span>
            <h2>Donor</h2>
            <p>Submit a multi-item donation pledge, get your Donation ID, or add more supplies anytime.</p>
            <span className="ws-portal-card__cta">Continue as Donor →</span>
          </button>

          <button
            type="button"
            className="ws-portal-card"
            onClick={() => onNavigate("/ngo")}
          >
            <span className="ws-portal-card__icon" aria-hidden="true">🏥</span>
            <h2>NGO</h2>
            <p>Register your organization, request urgent relief supplies, and check allocation responses.</p>
            <span className="ws-portal-card__cta">Continue as NGO →</span>
          </button>

          <button
            type="button"
            className="ws-portal-card"
            onClick={() => onNavigate("/admin")}
          >
            <span className="ws-portal-card__icon" aria-hidden="true">🧭</span>
            <h2>Admin</h2>
            <p>View live regional weather, assign donors to warehouses, and run relief distribution.</p>
            <span className="ws-portal-card__cta">Admin Sign In →</span>
          </button>
        </div>
      </section>

      <footer className="ws-footer">
        <span>Warm Share</span>
        <span>Assam · Meghalaya · Arunachal Pradesh</span>
      </footer>
    </div>
  );
}
