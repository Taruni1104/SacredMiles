import { useEffect, useState } from "react";
import { BookOpen, Film, Headphones } from "lucide-react";
import stories from "../research/destination-stories.json";
import mediaManifest from "../research/story-media.json";

export function safeMediaUrl(value) {
  if (typeof value !== "string") return null;
  if (/^\/stories\/[a-z0-9][a-z0-9._-]*\.(mp4|mp3|vtt)$/i.test(value)) return value;
  try {
    const parsed = new URL(value);
    // Only explicit public HTTPS URLs registered in the reviewed manifest.
    return parsed.protocol === "https:" && !parsed.username && !parsed.password ? parsed.href : null;
  } catch { return null; }
}

function SourceLinks({ sources }) {
  return <ul className="mb-0">
    {sources.filter(source => safeExternal(source.url)).map((source, i) =>
      <li key={source.url + i}><a href={source.url} target="_blank" rel="noreferrer">{source.publisher || "Editorial source"}</a>
        {source.supports && <> — {Array.isArray(source.supports) ? source.supports.join("; ") : source.supports}</>}
      </li>)}
  </ul>;
}

function safeExternal(value) {
  try { return new URL(value).protocol === "https:"; } catch { return false; }
}

export default function DestinationMediaPlayer({ destinationId }) {
  const story = stories[destinationId];
  const media = mediaManifest[destinationId];
  const video = media?.status === "available" && safeMediaUrl(media.video);
  const audio = ["available", "audio_only"].includes(media?.status) && safeMediaUrl(media.audio);
  const captions = media?.status === "available" && safeMediaUrl(media.captions);
  const downloadVideo = media?.status === "available" && safeMediaUrl(media.downloadVideo);
  const downloadAudio = ["available", "audio_only"].includes(media?.status) && safeMediaUrl(media.downloadAudio);
  const attributionUrl = ["available", "audio_only"].includes(media?.status) && safeExternal(media.attributionUrl) && media.attributionUrl;
  const videoAttributionUrl = safeExternal(media?.videoAttributionUrl) && media.videoAttributionUrl;
  const [mode, setMode] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { setMode(null); setError(""); }, [destinationId]);

  if (!story) return null;
  const count = story.sections.reduce((sum, section) => sum + section.text.split(/\s+/).length, 0);
  return <section className="card border-0 shadow-sm mb-3 sacred-story" id="story" aria-label={story.title}>
    <div className="card-body p-4">
      <p className="section-label mb-2">SacredMiles stories</p>
      <h2 className="h3">{story.title}</h2>
      <p className="text-secondary">A journey through the place, its history and living traditions. Devotional accounts are presented as beliefs, while imagined narrative framing is not archival evidence.</p>
      <div className="d-flex flex-wrap gap-2 align-items-center mb-3">
        <span className="badge text-bg-light"><BookOpen size={16} aria-hidden="true" /> {Math.max(1, Math.ceil(count / 180))} min read</span>
        {video ? <span className="badge text-bg-success"><Film size={15} aria-hidden="true" /> {media.regional ? "Regional film & podcast available" : "Film available"}</span> : audio ? <span className="badge text-bg-success"><Headphones size={15} aria-hidden="true" /> Podcast available</span> : <span className="badge text-bg-light">Written story available</span>}
      </div>
      {(video || audio) && <div className="mb-4">
        <p className="text-secondary mb-2">{media.kind || "Narrated documentary"} · {media.duration || (video ? "Video" : "Podcast")}</p>
        {media.contentNote && <p className="small text-secondary">{media.contentNote}</p>}
        {(media.externalVideo || media.externalAudio) && <p className="small text-secondary">Media is hosted in the verified public archive. If your browser cannot play it here, use the download links below.</p>}
        <div className="d-flex flex-wrap gap-2 mb-3">
          {video && <button type="button" className={`btn ${mode === "video" ? "btn-forest" : "btn-outline-forest"}`} aria-pressed={mode === "video"} onClick={() => { setMode("video"); setError(""); }}><Film size={18} aria-hidden="true" /> {media.regional ? "Watch regional film" : "Watch film"}</button>}
          {audio && <button type="button" className={`btn ${mode === "audio" ? "btn-forest" : "btn-outline-forest"}`} aria-pressed={mode === "audio"} onClick={() => { setMode("audio"); setError(""); }}><Headphones size={18} aria-hidden="true" /> Listen</button>}
        </div>
        {mode === "video" && video && <div className="ratio ratio-16x9 bg-dark rounded overflow-hidden">
          <video key={video} controls playsInline preload="none" aria-label={`Documentary: ${media.videoTitle || story.title}`} onError={() => setError("Film could not load in this browser. Download the film or read the complete story below.")}>
            <source src={video} type="video/mp4" onError={() => setError("Film could not load in this browser. Download the film below.")} />
            {captions && <track kind="captions" label="English" srcLang="en" src={captions} default />}
            Your browser does not support video playback.
          </video>
        </div>}
        {mode === "audio" && audio && <audio key={audio} controls preload="none" className="w-100" aria-label={`Narration: ${story.title}`} onError={() => setError("Audio could not load in this browser. Download the podcast or read the complete story below.")}><source src={audio} type="audio/mpeg" onError={() => setError("Audio could not load in this browser. Download the podcast below.")} /></audio>}
        {video && media.captionNote && <p className="small text-secondary mt-2">{media.captionNote}</p>}
        {(downloadVideo || downloadAudio) && <div className="d-flex flex-wrap gap-3 mt-3 small">{downloadVideo && <a href={downloadVideo} target="_blank" rel="noreferrer">{media.regional ? "Download regional film (MP4)" : "Download film (MP4)"}</a>}{downloadAudio && <a href={downloadAudio} target="_blank" rel="noreferrer">Download podcast (MP3)</a>}</div>}
        {error && <p className="alert alert-warning mt-2" role="alert">{error}</p>}
        <div className="small text-secondary mt-3">
          <h3 className="h6">{video ? "Film footage and license credits" : "Podcast narration and sources"}</h3>
          {video && <ul className="mb-2">
            {(media.credits || []).map((credit, i) => <li key={i}><a href={credit.url} target="_blank" rel="noreferrer">{credit.title}</a> — {credit.author}{credit.date ? `; ${credit.date}` : ""}. <a href={credit.licenseUrl} target="_blank" rel="noreferrer">{credit.license}</a>.</li>)}
          </ul>}
          {media.adaptationLicense && media.adaptationLicenseUrl && <p className="mb-1">Film adaptation: <a href={media.adaptationLicenseUrl} target="_blank" rel="noreferrer">{media.adaptationLicense}</a>.</p>}
          <p className="mb-1">{media.modifications}</p>
          {attributionUrl && <a href={attributionUrl} target="_blank" rel="noreferrer">{media.regional ? "Download shrine podcast attribution (JSON)" : "Download full attribution record (JSON)"}</a>}
          {videoAttributionUrl && <p className="mb-0"><a href={videoAttributionUrl} target="_blank" rel="noreferrer">Download regional film attribution (JSON)</a></p>}
        </div>
      </div>}
      {!video && <p className="alert alert-light border mb-4" role="note">{audio ? "A complete narrated podcast and written story are ready to explore." : "The complete written story is ready to explore."} A licensed-footage film has not yet been published for this destination.</p>}
      <div className="story-chapters">
        {story.sections.map((section, i) => <article key={i} className="story-chapter mb-4">
          <p className="small text-secondary mb-1">{section.category || "Story chapter"}</p>
          <h3 className="h5">{section.title}</h3>
          <p className="lh-lg mb-0">{section.text}</p>
        </article>)}
      </div>
      <details className="border rounded p-3 mt-3">
        <summary className="fw-semibold">Story sources and editorial notes</summary>
        <p className="small text-secondary mt-3">{story.review?.date ? `Catalogue sources reviewed ${story.review.date}. ` : ""}{story.review?.notes || ""} Opening hours and access can change; confirm with the appropriate visitor authority.</p>
        <SourceLinks sources={story.sources} />
      </details>
    </div>
  </section>;
}
