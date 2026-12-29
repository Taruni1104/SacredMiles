import { getTransportProviderLinks } from "../legacy/lib/transport/provider-links";
import { MapPin, Moon, Plane, Utensils } from "lucide-react";

function ActivityIcon({ type }) {
  if (type === "travel") return <Plane className="icon" />;
  if (type === "meal") return <Utensils className="icon" />;
  if (type === "darshan") return <span className="emoji-icon">🕉️</span>;
  if (type === "experience") return <Moon className="icon" />;
  if (type === "sightseeing" || type === "visit") return <MapPin className="icon" />;
  return null;
}

function formatDriveDuration(value) {
  const seconds = Number.parseFloat(String(value).replace(/s$/, ""));
  if (!Number.isFinite(seconds)) return "unavailable";
  const minutes = Math.round(seconds / 60);
  const hours = Math.floor(minutes / 60);
  return hours ? `${hours} hr ${minutes % 60} min` : `${minutes} min`;
}

export default function ItineraryTimeline({ days, legs = [] }) {
  return (
    <div className="timeline-line ms-3 ms-md-5">
      {days.map((day) => (
        <article className="timeline-item" key={day.day}>
          <span className="timeline-dot" />
          <p className="section-label mb-1">Day {day.day}{day.date ? ` · ${day.date}` : ""}</p>
          <h3>{day.location}</h3>
          {day.description && <p className="text-secondary">{day.description}</p>}
          {legs[day.day - 1] && (
            <p className="small text-secondary">
              {Number.isFinite(legs[day.day - 1].roadDistanceMeters)
                ? `Google Routes estimate: ${Math.round(legs[day.day - 1].roadDistanceMeters / 1000)} km, approximately ${formatDriveDuration(legs[day.day - 1].roadDuration)}.`
                : `Straight-line estimate: ${legs[day.day - 1].straightLineDistanceKm} km; road distance unavailable.${Number.isFinite(legs[day.day - 1].planningTravelHours) ? ` Planning allowance: ${legs[day.day - 1].planningTravelHours} hours (not a verified ETA).` : ""}`}
            </p>
          )}
          {legs[day.day-1] && <div className="mb-3"><p className="small text-secondary mb-2">External search only; fares, dates and availability not verified.</p><div className="d-flex flex-wrap gap-2">{getTransportProviderLinks({origin:legs[day.day-1].origin.name,destination:day.location,date:day.date || "your selected travel date"}).map(item=><a className="btn btn-sm btn-outline-forest" key={item.id} href={item.href} target="_blank" rel="noreferrer">{item.label}</a>)}</div></div>}
          <div className="vstack gap-3">
            {day.activities.map((activity, index) => (
              <div className="activity-card" key={`${day.day}-${index}`}>
                <ActivityIcon type={activity.type} />
                <div>
                  <span>{activity.activity}</span>
                </div>
              </div>
            ))}
          </div>
        </article>
      ))}
    </div>
  );
}
