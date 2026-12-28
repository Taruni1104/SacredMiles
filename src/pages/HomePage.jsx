import { Camera, Scale, ArrowRight } from "lucide-react";
import { useNavigate } from "react-router-dom";

function Icon({ name }) {
  if (name === "Om") return <span className="display-5">🕉️</span>;
  if (name === "Camera") return <Camera size={48} />;
  if (name === "Scale") return <Scale size={48} />;
  return null;
}

export default function HomePage({ tripTypes }) {
  const navigate = useNavigate();
  return (
    <main className="min-vh-100">
      <section className="hero-panel py-5">
        <div className="container py-5 text-center">
          <p className="section-label">SacredMiles · The art of a meaningful journey</p>
          <h1 className="display-2 fw-bold mb-4">Your journey deserves more than a <span className="text-warning fst-italic">checklist.</span></h1>
          <p className="lead mx-auto mb-4" style={{ maxWidth: "42rem" }}>Every sacred place has a story. Every route has a rhythm. Every journey has a budget. Bring it all together in one thoughtful travel companion.</p>
          <div className="d-flex flex-wrap justify-content-center gap-3">
            <button type="button" className="btn btn-light btn-lg" onClick={() => navigate("/tours")}>Explore destinations</button>
            <button type="button" className="btn btn-outline-light btn-lg" onClick={() => navigate("/planner")}>Preview a journey</button>
          </div>
        </div>
      </section>
      <section className="container py-5">
        <div className="row g-4">
          {tripTypes.map((type) => (
            <div className="col-12 col-md-4" key={type.id}>
              <article className="journey-card h-100 rounded-3 p-4 d-flex flex-column">
                <div className="mb-4 text-forest"><Icon name={type.icon} /></div>
                <h2 className="h3 mb-3">{type.title}</h2>
                <p className="text-secondary flex-grow-1">{type.description}</p>
                <button type="button" className="btn btn-forest w-100 mt-3" onClick={() => navigate(`/planner?type=${type.id}`)}>
                  Plan this journey <ArrowRight className="ms-2" size={18} />
                </button>
              </article>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
