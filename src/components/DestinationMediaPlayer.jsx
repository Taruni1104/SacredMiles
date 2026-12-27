import { useEffect, useState } from "react";
import { Headphones, Play, Video } from "lucide-react";
import api, { apiError } from "../api.js";

const apiOrigin = (import.meta.env.VITE_API_URL || "").replace(/\/+$/, "");
const mediaUrl = (path) => apiOrigin + path;

export default function DestinationMediaPlayer({ destinationId }) {
  const [episode, setEpisode] = useState(null);
  const [error, setError] = useState("");
  const [mode, setMode] = useState(null);

  useEffect(() => {
    let active = true;
    setEpisode(null);
    setMode(null);
    setError("");
    api.get(`/api/destination-media/${encodeURIComponent(destinationId)}`)
      .then(({ data }) => { if (active) setEpisode(data); })
      .catch((err) => { if (active) setError(apiError(err, "Story media could not be loaded.")); });
    return () => { active = false; };
  }, [destinationId]);

  return (
    <section className="card border-0 shadow-sm mb-3" aria-label="Destination podcast and video">
      <div className="card-body p-4">
        <p className="section-label mb-2">SacredMiles stories</p>
        <h2 className="h4">Watch or listen to this destination</h2>
        <p className="text-secondary">A short, narrated catalogue episode with illustrative visual cards and captions. No account is needed.</p>
        {error && <p className="alert alert-warning" role="alert">{error}</p>}
        {!episode && !error && <p role="status">Loading episode details…</p>}
        {episode && <>
          <div className="d-flex gap-2 flex-wrap mb-3">
            <button type="button" className={`btn ${mode === "video" ? "btn-forest" : "btn-outline-forest"}`} aria-pressed={mode === "video"} onClick={() => { setError(""); setMode("video"); }}><Video size={18} /> Watch video</button>
            <button type="button" className={`btn ${mode === "audio" ? "btn-forest" : "btn-outline-forest"}`} aria-pressed={mode === "audio"} onClick={() => { setError(""); setMode("audio"); }}><Headphones size={18} /> Listen to podcast</button>
          </div>
          {mode === "video" && <div className="ratio ratio-16x9 bg-dark rounded overflow-hidden">
            <video key={episode.video} controls playsInline preload="none" onError={() => setError("Video could not load. Please try again shortly.")}>
              <source src={mediaUrl(episode.video)} type="video/mp4" />
              <track kind="captions" label="English" srcLang="en" src={mediaUrl(episode.captions)} default />
              Your browser does not support video playback.
            </video>
          </div>}
          {mode === "audio" && <audio key={episode.audio} controls preload="none" className="w-100" onError={() => setError("Audio could not load. Please try again shortly.")}><source src={mediaUrl(episode.audio)} type="audio/mpeg" />Your browser does not support audio playback.</audio>}
          {mode && <p className="small text-secondary mt-2"><Play size={14} /> Press play. First-time offline rendering can take a short moment.</p>}
          <details className="mt-3">
            <summary className="fw-semibold">Read episode transcript</summary>
            {episode.sections.map((section) => <div className="mt-3" key={section.title}><h3 className="h6">{section.title}</h3><p>{section.text}</p></div>)}
          </details>
          <p className="small text-secondary mt-3 mb-0">{episode.disclaimer}</p>
        </>}
      </div>
    </section>
  );
}
