import { useState } from "react";

const WX_COLORS = ["#BFE3FF", "#5DA9F5", "#2563EB", "#1E3A8A", "#0B1B4D"];

function severityLevel(city, mode) {
  const scores = city.scores || {};
  if (mode === "cold") {
    const score = Math.max(Number(scores.blankets || 0), Number(scores.warm_clothes || 0));
    if (score >= 0.8) return 5;
    if (score >= 0.6) return 4;
    if (score >= 0.4) return 3;
    if (score >= 0.2) return 2;
    return 1;
  }
  const rainScore = Number(scores.tarpaulin_sheets || 0);
  if (rainScore >= 0.8) return 5;
  if (rainScore >= 0.6) return 4;
  if (rainScore >= 0.4) return 3;
  if (rainScore >= 0.2) return 2;
  return 1;
}

function weatherIcon(city, mode) {
  if (mode === "rain" || (city.total_rain_mm != null && city.total_rain_mm >= 2)) return "🌧️";
  if (city.min_temp_c != null && city.min_temp_c <= 5) return "❄️";
  if (city.min_temp_c != null && city.min_temp_c <= 10) return "🌫️";
  return "⛅";
}

export default function RegionalWeatherMap({ cities = [] }) {
  const [mode, setMode] = useState("cold");
  const [active, setActive] = useState(null);
  const selected = active || cities.find((c) => c.name === "Tawang") || cities[0];

  return (
    <section className="weather-widget" aria-label="Northeast India Weather Map">
      <div className="weather-widget-head">
        <div>
          <h3>Regional Weather Map</h3>
          <p className="muted small">Assam · Meghalaya · Arunachal Pradesh</p>
        </div>
        <span className="badge">Open-Meteo 48h</span>
      </div>

      <div className="ws-weather-toolbar">
        <div className="ws-weather-toggle" role="group" aria-label="Weather layer">
          <button type="button" aria-pressed={mode === "cold"} onClick={() => setMode("cold")}>
            Cold
          </button>
          <button type="button" aria-pressed={mode === "rain"} onClick={() => setMode("rain")}>
            Rain
          </button>
        </div>
        <span className="muted small">
          {mode === "cold" ? "Cold-response score" : "Rain-response score"}
        </span>
      </div>

      <div className="weather-svg-wrap">
        <svg viewBox="0 0 100 94" className="weather-svg" role="img" aria-label="Weather heatmap of Assam, Meghalaya, and Arunachal Pradesh">
          <defs>
            <radialGradient id="wx-grad-arunachal" cx="56%" cy="22%" r="42%">
              <stop offset="0%" stopColor="#2563EB" stopOpacity="0.45" />
              <stop offset="100%" stopColor="#5DA9F5" stopOpacity="0.10" />
            </radialGradient>
            <radialGradient id="wx-grad-assam" cx="52%" cy="54%" r="42%">
              <stop offset="0%" stopColor="#5DA9F5" stopOpacity="0.34" />
              <stop offset="100%" stopColor="#BFE3FF" stopOpacity="0.08" />
            </radialGradient>
            <radialGradient id="wx-grad-meghalaya" cx="32%" cy="72%" r="28%">
              <stop offset="0%" stopColor="#2563EB" stopOpacity="0.40" />
              <stop offset="100%" stopColor="#5DA9F5" stopOpacity="0.10" />
            </radialGradient>
          </defs>

          {/* Stylized Arunachal Pradesh */}
          <path
            d="M27 29 L33 17 L44 13 L56 17 L68 13 L82 10 L94 18 L92 31 L82 32 L72 28 L59 35 L47 36 L34 38 Z"
            fill="url(#wx-grad-arunachal)"
            stroke="rgba(169,164,242,0.55)"
            strokeWidth="0.7"
          />
          <text x="54" y="19" className="map-state-label">Arunachal Pradesh</text>

          {/* Stylized Assam */}
          <path
            d="M12 58 L26 48 L41 44 L56 38 L71 31 L86 29 L91 37 L79 44 L66 51 L55 59 L46 61 L30 62 L18 63 Z M49 69 L59 68 L63 83 L55 89 L46 82 Z"
            fill="url(#wx-grad-assam)"
            stroke="rgba(169,164,242,0.45)"
            strokeWidth="0.7"
          />
          <text x="64" y="48" className="map-state-label">Assam</text>

          {/* Stylized Meghalaya */}
          <path
            d="M13 66 L28 63 L43 64 L50 71 L45 81 L31 82 L15 76 Z"
            fill="url(#wx-grad-meghalaya)"
            stroke="rgba(169,164,242,0.55)"
            strokeWidth="0.7"
          />
          <text x="24" y="88" className="map-state-label">Meghalaya</text>

          {cities.map((c) => {
            const level = severityLevel(c, mode);
            const color = WX_COLORS[level - 1];
            const isSel = selected?.id === c.id;
            const isHigh = c.alert_level === "HIGH";
            return (
              <g
                key={c.id}
                className={`map-pin ${isHigh ? "map-pin--high" : ""}`}
                transform={`translate(${c.x}, ${c.y})`}
                onMouseEnter={() => setActive(c)}
                onClick={() => setActive(c)}
              >
                <circle className="map-glow" r={isSel ? 8.2 : 6.4} fill={color} fillOpacity="0.45" />
                <circle r={isSel ? 3.2 : 2.5} fill={color} stroke="#ffffff" strokeWidth="0.85" />
                <text y="-4.8" textAnchor="middle" className="map-city-temp">
                  {mode === "cold"
                    ? c.min_temp_c != null
                      ? `${Math.round(c.min_temp_c)}°`
                      : "—"
                    : c.total_rain_mm != null
                    ? `${Math.round(c.total_rain_mm)}mm`
                    : "—"}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {selected && (
        <div className="weather-readout">
          <span className="weather-readout-icon" aria-hidden="true">
            {weatherIcon(selected, mode)}
          </span>
          <div className="weather-readout-text">
            <strong>
              {selected.name} <span className="muted small">({selected.state})</span>
            </strong>
            <div className="small muted">
              Min {selected.min_temp_c != null ? `${selected.min_temp_c} °C` : "—"} · Rain{" "}
              {selected.total_rain_mm != null ? `${selected.total_rain_mm} mm` : "—"}
            </div>
          </div>
          <span className={`badge badge-alert-${(selected.alert_level || "low").toLowerCase()}`}>
            {selected.alert_level || "LOW"}
          </span>
        </div>
      )}

      <div className="ws-weather-legend" aria-label="Weather intensity legend">
        <span>Lower impact</span>
        <span className="ws-weather-swatches">
          {WX_COLORS.map((hex, i) => (
            <i key={i} className="ws-wx-swatch" style={{ color: hex, background: hex }} />
          ))}
        </span>
        <span>Higher impact</span>
      </div>
    </section>
  );
}
