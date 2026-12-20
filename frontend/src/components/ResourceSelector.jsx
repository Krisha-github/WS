import { RESOURCES } from "../api.js";

export default function ResourceSelector({ value, onChange, prefix = "res" }) {
  function toggle(resKey) {
    const cur = Number(value[resKey] || 0);
    onChange({
      ...value,
      [resKey]: cur > 0 ? 0 : 10,
    });
  }

  function setQty(resKey, raw) {
    const n = Math.max(0, parseInt(raw || "0", 10) || 0);
    onChange({ ...value, [resKey]: n });
  }

  return (
    <div className="res-selector-grid">
      {RESOURCES.map((r) => {
        const qty = Number(value[r.value] || 0);
        const checked = qty > 0;
        return (
          <div
            key={r.value}
            className={`res-card ${checked ? "selected" : ""}`}
          >
            <label className="res-card-check" htmlFor={`${prefix}-${r.value}`}>
              <input
                id={`${prefix}-${r.value}`}
                type="checkbox"
                checked={checked}
                onChange={() => toggle(r.value)}
              />
              <span className="res-icon" aria-hidden="true">
                {r.icon}
              </span>
              <span className="res-title">{r.label}</span>
            </label>
            <div className="res-qty-row">
              <span className="res-qty-label">Qty</span>
              <input
                type="number"
                min="0"
                className="res-qty-input"
                aria-label={`${r.label} quantity`}
                value={qty}
                onChange={(e) => setQty(r.value, e.target.value)}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
