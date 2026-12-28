import { Link } from 'react-router-dom';
import { getTransportProviderLinks } from '../legacy/lib/transport/provider-links';
const files = import.meta.glob('../legacy/content/destinations/*.json', {eager:true, import:'default'});
export const draftResearch = Object.fromEntries(Object.values(files).map(item => [item.id,item]));
const officialLinks = {
  kashi:[['Official temple portal','https://www.shrikashivishwanath.org/']],
  tirupati:[['Official TTD darshan, seva and accommodation portal','https://tirupatibalaji.ap.gov.in/']],
  somnath:[['Official Somnath Trust portal','https://somnath.org/']]
};
export default function LegacyStory({destination}) {
  const data = draftResearch[destination.id];
  if (!data) return null;
  const narrative = [['Historical background','historicalBackground'],['Religious significance','religiousSignificance'],['Legends and traditions','legendsAndTraditions'],['Architecture','architecture'],['Rituals and festivals','ritualsAndFestivals']];
  const sourceRefs = data.sources || [];
  const visitor = data.visitorInformation || {};
  const reach = data.howToReach || {};
  return <section aria-label="Original destination research" className="mt-4">
    <p className="section-label">From the original SacredMiles research archive</p><h2 className="h2">The story behind this place</h2>
    <div className="alert alert-warning"><strong>Research draft.</strong> Restored from the October 2026 catalogue. Statements, visitor rules, timings and fees have not completed verification. Tradition and legend are distinct from documented facts; confirm current information with the official provider.</div>
    {data.overview && <p className="lead">{data.overview}</p>}
    {narrative.map(([title, field]) => data[field]?.text && <article className="card border-0 shadow-sm mb-3" key={field}><div className="card-body"><h3 className="h4">{title}</h3><p className="small text-secondary">{data[field].classification?.replace(/-/g,' ')} · {data[field].completeness || 'draft'} · Not independently reviewed</p><p>{data[field].text}</p></div></article>)}
    {data.thingsToExplore?.length>0 && <article className="card border-0 shadow-sm mb-3"><div className="card-body"><h3 className="h4">Things to explore</h3>{data.thingsToExplore.map((item,i)=><div key={i} className="border-bottom py-2"><strong>{item.name}</strong><p className="mb-1">{item.description}</p></div>)}</div></article>}
    <article className="card border-0 shadow-sm mb-3"><div className="card-body"><h3 className="h4">Visitor information &amp; how to reach</h3>
      {visitor.openingHours?.summary && <p><strong>Opening hours (draft):</strong> {visitor.openingHours.summary}</p>}{visitor.entryFee?.notes && <p><strong>Fees:</strong> {visitor.entryFee.notes}</p>}{visitor.dressCode && <p><strong>Dress code:</strong> {visitor.dressCode}</p>}{visitor.accessibilityNotes && <p><strong>Accessibility:</strong> {visitor.accessibilityNotes}</p>}
      {reach.nearestAirport?.name && <p><strong>Airport:</strong> {reach.nearestAirport.name}</p>}{reach.nearestRailway?.name && <p><strong>Railway:</strong> {reach.nearestRailway.name}</p>}{reach.roadAccess && <p>{reach.roadAccess}</p>}{reach.localTransport && <p>{reach.localTransport}</p>}
      {data.bestTimeToVisit && <p><strong>Best time to visit:</strong> {data.bestTimeToVisit}</p>}
    </div></article>
    {data.nearbyPlaces?.length>0 && <article className="card border-0 shadow-sm mb-3"><div className="card-body"><h3 className="h4">Nearby destinations</h3>{data.nearbyPlaces.map((place,i)=><div key={i} className="py-2">{draftResearch[place.id] ? <Link to={'/destinations/'+place.id}>{place.name}</Link> : place.name}<p className="mb-1 small text-secondary">{place.notes}</p></div>)}</div></article>}
    <article className="card border-0 shadow-sm mb-3"><div className="card-body"><h3 className="h4">Official resources &amp; research references</h3>{(officialLinks[destination.id] || []).map(([label,url])=><p key={url}><a href={url} target="_blank" rel="noreferrer">{label}</a> <small>Previously checked October 2026; confirm current details.</small></p>)}{sourceRefs.filter(item=>typeof item.url==='string' && item.url.startsWith('https://')).map(item=><p key={item.id}><a href={item.url} target="_blank" rel="noreferrer">{item.title || item.publisher}</a> · {item.verificationStatus || 'unverified'} · {item.accessedDate || 'date not recorded'}</p>)}</div></article>
    <article className="card border-0 shadow-sm mb-3"><div className="card-body"><h3 className="h4">Explore transport</h3><p>Provider links are external searches, not availability checks or confirmed bookings.</p><div className="d-flex flex-wrap gap-2">{getTransportProviderLinks({origin:'your starting location',destination:destination.name,date:'your travel date'}).map(item=><a className="btn btn-outline-forest" key={item.id} href={item.href} target="_blank" rel="noreferrer">{item.label}</a>)}</div></div></article>
  </section>;
}
