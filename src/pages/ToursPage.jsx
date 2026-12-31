import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { MapPin, Search } from "lucide-react";
import { fetchBucketList, toggleBucketList, useSession } from "../storage.jsx";
import api, { apiError } from "../api.js";

export default function ToursPage({ destinations }) {
  const session = useSession();
  const [searchTerm, setSearchTerm] = useState("");
  const [bucketList, setBucketList] = useState([]);
  const [bucketError, setBucketError] = useState("");
  const [savingDestinationId, setSavingDestinationId] = useState("");
  const [stories, setStories] = useState({});
  const [storyErrors, setStoryErrors] = useState({});
  const [loadingStoryId, setLoadingStoryId] = useState("");
  const term = searchTerm.toLowerCase();
  const filtered = destinations.filter((destination) =>
    `${destination.name} ${destination.state} ${destination.siteType} ${destination.tradition}`.toLowerCase().includes(term)
  );

  useEffect(() => {
    let active = true;
    if (!session) {
      setBucketList([]);
      setBucketError("");
      return () => { active = false; };
    }
    fetchBucketList()
      .then((items) => {
        if (active) {
          setBucketList(items);
          setBucketError("");
        }
      })
      .catch((error) => {
        if (active) setBucketError(error.message);
      });
    return () => { active = false; };
  }, [session?.id]);

  async function toggle(destination) {
    const currentlySaved = bucketList.some((item) => item.destinationId === destination.id);
    setSavingDestinationId(destination.id);
    setBucketError("");
    try {
      await toggleBucketList(destination, currentlySaved);
      setBucketList((current) => currentlySaved
        ? current.filter((item) => item.destinationId !== destination.id)
        : [{ ...destination, destinationId: destination.id }, ...current]);
    } catch (error) {
      setBucketError(error.message);
    } finally {
      setSavingDestinationId("");
    }
  }

  async function generateStory(destination) {
    setLoadingStoryId(destination.id);
    setStoryErrors((previous) => ({ ...previous, [destination.id]: "" }));
    try {
      const response = await api.post("/api/temple-story", { destinationId: destination.id });
      setStories((previous) => ({ ...previous, [destination.id]: response.data }));
    } catch (error) {
      setStoryErrors((previous) => ({ ...previous, [destination.id]: apiError(error, "Could not generate the temple story.") }));
    } finally {
      setLoadingStoryId("");
    }
  }

  return (
    <main className="container py-5">
      <header className="mx-auto mb-5 text-center" style={{ maxWidth: "42rem" }}>
        <p className="section-label">Explore with intention</p>
        <h1 className="display-5 mb-3">Sacred destinations</h1>
        <p className="text-secondary">Explore sacred and cultural places across India. Search by name, location, site type, or tradition.</p>
        <div className="input-group mt-4">
          <span className="input-group-text bg-white"><Search size={18} /></span>
          <input type="text" placeholder="Search destinations..." aria-label="Search destinations by name, location, site type, or tradition" className="form-control" value={searchTerm} onChange={(event) => setSearchTerm(event.target.value)} />
        </div>
      </header>
      {!session && <p className="text-center text-secondary">Log in to save destinations to your bucket list.</p>}
      {bucketError && <p className="alert alert-danger" role="alert">{bucketError}</p>}
      <div className="row g-4">
        {filtered.map((destination) => (
          <div className="col-12 col-md-6 col-lg-4" key={destination.id}>
            <article className="card h-100 border-0 shadow-sm">
              <div className="destination-image">
                <div><h2 className="h4 mb-2">{destination.name}</h2><div className="small"><MapPin size={16} /> {destination.state}</div></div>
              </div>
              <div className="card-body d-flex flex-column">
                <p className="text-secondary">{destination.description}</p>
                <div className="d-flex flex-wrap gap-2 mb-3">
                  <span className="badge text-bg-light">{destination.siteType.replace(/_/g, " ")}</span>
                  <span className="badge text-bg-light">{destination.tradition}</span>
                </div>
                <p className="small text-warning-emphasis">Read the destination story and source-reviewed visitor guide.</p>
                <Link className="btn btn-outline-forest w-100 mb-2" to={`/destinations/${destination.id}`}>Read story & destination guide</Link>
                {session ? (
                  <button type="button" className="btn btn-outline-forest w-100 mt-auto" disabled={savingDestinationId === destination.id} onClick={() => toggle(destination)}>
                    {savingDestinationId === destination.id
                      ? "Saving..."
                      : bucketList.some((item) => item.destinationId === destination.id)
                        ? "Remove from bucket list"
                        : "Add to bucket list"}
                  </button>
                ) : (
                  <Link className="btn btn-outline-forest w-100 mt-auto" to="/login">Log in to save</Link>
                )}
                {destination.storyEligible && (
                  session ? (
                    <button
                      type="button"
                      className="btn btn-forest w-100 mt-2"
                      disabled={loadingStoryId === destination.id}
                      onClick={() => generateStory(destination)}
                    >
                      {loadingStoryId === destination.id ? "Generating story..." : "Generate temple story"}
                    </button>
                  ) : (
                    <Link className="btn btn-forest w-100 mt-2" to="/register">Create account for temple stories</Link>
                  )
                )}
                {storyErrors[destination.id] && (
                  <p className="small text-danger mt-2 mb-0" role="alert">{storyErrors[destination.id]}</p>
                )}
                {stories[destination.id] && (
                  <section className="border-top mt-3 pt-3" aria-live="polite">
                    <h3 className="h6">AI-generated cultural story</h3>
                    <p className="small">{stories[destination.id].story}</p>
                    <p className="small text-secondary mb-0">{stories[destination.id].disclaimer}</p>
                  </section>
                )}
              </div>
            </article>
          </div>
        ))}
      </div>
      {filtered.length === 0 && <p className="text-center text-secondary lead py-5">No destinations found matching your search.</p>}
    </main>
  );
}
