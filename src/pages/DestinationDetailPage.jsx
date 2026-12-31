import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { fetchBucketList, toggleBucketList, useSession } from "../storage.jsx";
import PriceReport from "../components/PriceReport.jsx";
import LegacyStory, { draftResearch } from "../components/LegacyStory.jsx";
import DestinationResearch, { destinationResearch } from "../components/DestinationResearch.jsx";
import DestinationMediaPlayer from "../components/DestinationMediaPlayer.jsx";

function ContentSection({ title, children }) {
  return (
    <section className="card border-0 shadow-sm mb-3">
      <div className="card-body">
        <h2 className="h5">{title}</h2>
        {children}
      </div>
    </section>
  );
}

export default function DestinationDetailPage({ destinations, loading }) {
  const { destinationId } = useParams();
  const session = useSession();
  const destination = destinations.find((item) => item.id === destinationId);
  const [isSaved, setIsSaved] = useState(false);
  const [saveMessage, setSaveMessage] = useState("");
  const [saveError, setSaveError] = useState("");

  useEffect(() => {
    let active = true;
    if (!session || !destination) {
      setIsSaved(false);
      return () => { active = false; };
    }
    fetchBucketList()
      .then((items) => {
        if (active) setIsSaved(items.some((item) => item.destinationId === destination.id));
      })
      .catch((error) => {
        if (active) setSaveError(error.message);
      });
    return () => { active = false; };
  }, [destination?.id, session?.id]);

  if (loading) {
    return <main className="container py-5"><p role="status">Loading destination...</p></main>;
  }

  if (!destination) {
    return (
      <main className="container py-5 text-center">
        <h1>Destination not found</h1>
        <p className="text-secondary">This place is not in the current SacredMiles catalogue.</p>
        <Link className="btn btn-forest" to="/tours">Back to destinations</Link>
      </main>
    );
  }

  const content = destination.content;
  const hasArchive = Boolean(draftResearch[destination.id]);
  const hasResearch = Boolean(destinationResearch[destination.id]);

  async function toggleSavedPlace() {
    setSaveError("");
    setSaveMessage("");
    try {
      const added = await toggleBucketList(destination, isSaved);
      setIsSaved(added);
      setSaveMessage(added ? "Saved to your bucket list." : "Removed from your bucket list.");
    } catch (error) {
      setSaveError(error.message);
    }
  }

  return (
    <main className="container py-5">
      <nav aria-label="Breadcrumb" className="mb-4">
        <Link to="/tours">Destinations</Link>
        <span className="text-secondary"> / {destination.name}</span>
      </nav>
      <header className="mb-4">
        <p className="section-label">Destination overview</p>
        <h1>{destination.name}</h1>
        <p className="text-secondary">{destination.state} · {destination.siteType.replace(/_/g, " ")}</p>
        <p className="small text-warning-emphasis" role="note">
          {hasResearch ? "See the source review and current visitor guidance below." : "This destination’s taxonomy and catalogue summary are provisional and have not completed source review."}
        </p>
        <div className="d-flex flex-wrap gap-2">
          <Link className="btn btn-forest" to={`/planner?destination=${encodeURIComponent(destination.id)}`}>
            Add as a must-visit
          </Link>
          {session ? (
            <button type="button" className="btn btn-outline-forest" onClick={toggleSavedPlace}>
              {isSaved ? "Remove from bucket list" : "Save to bucket list"}
            </button>
          ) : (
            <Link className="btn btn-outline-forest" to="/login">Log in to save this place</Link>
          )}
        </div>
        {saveMessage && <p className="small text-success mt-2 mb-0" role="status">{saveMessage}</p>}
        {saveError && <p className="small text-danger mt-2 mb-0" role="alert">{saveError}</p>}
      </header>

      <div className="row g-4">
        <div className="col-12 col-lg-8">
          <DestinationMediaPlayer key={destination.id} destinationId={destination.id} />
          {hasResearch ? <DestinationResearch destination={destination} archive={draftResearch[destination.id]} /> : <LegacyStory destination={destination} />}
          <PriceReport key={`${destination.id}:${session?.id || "guest"}`} destination={destination} />
          {!hasResearch && <ContentSection title="Catalogue summary">
            <p className="mb-0">{destination.description}</p>
            <p className="small text-secondary mt-2 mb-0">Not independently verified; see source-review status below.</p>
          </ContentSection>}
          {(!hasResearch && (!hasArchive || content.historicalBackground)) && (<ContentSection title="Historical background">
            <p className="text-secondary mb-0">
              {content.historicalBackground || "No source-reviewed historical background is available yet."}
            </p>
          </ContentSection>)}
          {(!hasResearch && (!hasArchive || content.religiousSignificance)) && (<ContentSection title="Religious or cultural significance">
            <p className="text-secondary mb-0">
              {content.religiousSignificance || "No source-reviewed significance statement is available yet."}
            </p>
          </ContentSection>)}
          {(!hasResearch && (!hasArchive || content.legendsAndTraditions)) && (<ContentSection title="Legends and traditions">
            <p className="text-secondary mb-0">
              {content.legendsAndTraditions || "Traditions and legends have not yet been researched for this entry."}
            </p>
          </ContentSection>)}
          {(!hasResearch && (!hasArchive || content.nearbyAttractions.length > 0)) && (<ContentSection title="Nearby attractions">
            {content.nearbyAttractions.length
              ? <ul className="mb-0">{content.nearbyAttractions.map((item) => <li key={item.id}>{item.name}</li>)}</ul>
              : <p className="text-secondary mb-0">No nearby attractions have been source-reviewed for this entry.</p>}
          </ContentSection>)}
          {(!hasResearch && (!hasArchive || content.sources.length > 0)) && (<ContentSection title="Sources and review status">
            {content.sources.length ? (
              <ul className="mb-0">
                {content.sources.map((source) => (
                  <li key={source.id}>
                    <a href={source.url} target="_blank" rel="noreferrer">{source.title}</a>
                    <span className="text-secondary">
                      {" "}— {source.publisher}; {source.authorityType || "source type not classified"};
                      {" "}accessed {source.accessedAt || "date not recorded"}; supports: {source.claimsSupported.join(", ")}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-secondary mb-0">No sources are registered yet. This entry remains unverified.</p>
            )}
            <p className="small text-secondary mt-2 mb-0">
              Status: {content.verification.status.replace(/_/g, " ")}
              {content.verification.reviewedAt ? ` · Reviewed ${content.verification.reviewedAt}` : ""}
            </p>
          </ContentSection>)}
        </div>
        <aside className="col-12 col-lg-4">
          {(!hasResearch && (!hasArchive || content.visitorInformation.summary)) && (<ContentSection title="Visitor information">
            <p className="text-secondary mb-0">
              {content.visitorInformation.summary || "Opening hours, access rules, and visitor guidance are not verified."}
            </p>
          </ContentSection>)}
          {(!hasResearch && (!hasArchive || content.travelInformation.summary)) && (<ContentSection title="Travel information">
            <p className="text-secondary mb-0">
              {content.travelInformation.summary || "Transport and access details are not verified."}
            </p>
          </ContentSection>)}
          <ContentSection title="Photography">
            <p className="text-secondary mb-0">
              No rights-reviewed destination images or gallery assets are available for this entry.
            </p>
          </ContentSection>
        </aside>
      </div>
    </main>
  );
}
