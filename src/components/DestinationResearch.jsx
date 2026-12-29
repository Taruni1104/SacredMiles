import { Link } from 'react-router-dom';
import { getTransportProviderLinks } from '../legacy/lib/transport/provider-links';
import records from '../research/destination-research.json';
export const destinationResearch = records;
const sectionNames=[['Catalogue summary','summary'],['Historical background','history'],['Religious or cultural significance','significance']];
const Card=({title,children})=><article className="card border-0 shadow-sm mb-3"><div className="card-body"><h2 className="h4">{title}</h2>{children}</div></article>;
const statusText=value=>typeof value==='string'?value.replaceAll('_',' '):dataText(value);
const dataText=value=>typeof value==='string' ? value : Array.isArray(value) ? value.join(' · ') : '';
export default function DestinationResearch({destination,archive}) {
 const r=records[destination.id]; if(!r)return null;
 const hours=r.hours || {}, official=r.officialLink || {}, review=r.review || {};
 return <section aria-label="Destination research" className="mt-4">
 <div className="alert alert-light border"><strong>Source review:</strong> {statusText(review.status)||'Review pending'}{review.date&&<> · Checked {review.date}</>}<div>{dataText(review.notes)}</div><small>Verify opening hours and access restrictions before travelling. Religious traditions are presented as beliefs, not historical proof.</small></div>
 {sectionNames.map(([title,key])=><Card title={title} key={key}><p className="mb-0">{dataText(r[key])||'Not independently verified.'}</p></Card>)}
 <Card title="Legends and traditions">{(r.legends||[]).length?r.legends.map((item,i)=><p key={i}><strong>{item.type||'Tradition'}:</strong> {item.text}</p>):<p>No independently sourced tradition confirmed.</p>}</Card>
 <Card title="Nearby attractions">{(r.nearby||[]).length?<ul>{r.nearby.map((item,i)=><li key={i}>{typeof item==='string'?item:item.name}</li>)}</ul>:<p>No source-reviewed nearby attractions confirmed.</p>}</Card>
 <Card title="Opening and closing hours"><p className={/clos|suspend/i.test(dataText(hours.status))?'alert alert-warning':''}><strong>{statusText(hours.status)||'Current timings unverified'}</strong></p>{hours.regular&&<p><strong>Regular schedule:</strong> {dataText(hours.regular)}</p>}{hours.seasonal&&<p><strong>Seasonal or temporary changes:</strong> {dataText(hours.seasonal)}</p>}{hours.ritualNotes&&<p>{dataText(hours.ritualNotes)}</p>}<p className="small text-secondary">Confirm same-day hours, festival schedules, temporary closures and access rules before leaving.</p>{(hours.sourceUrls||[]).filter(u=>typeof u==='string'&&u.startsWith('https://')).map(url=><p key={url}><a href={url} target="_blank" rel="noreferrer">Timing source</a></p>)}</Card>
 <Card title="Official temple or visitor website">{official.url&&official.url.startsWith('https://')?<p><a className="btn btn-outline-forest" target="_blank" rel="noreferrer" href={official.url}>{official.label||'Official visitor information'}</a><br/><small>{statusText(official.type)}</small></p>:<p>No dedicated official website confirmed; consult the relevant public authority listed in the sources.</p>}</Card>
 <Card title="Sources and review status"><p>{statusText(review.status)} · {review.date||'Review date not recorded'}</p><ul>{(r.sources||[]).filter(s=>typeof s.url==='string'&&s.url.startsWith('https://')).map((s,i)=><li key={i}><a href={s.url} target="_blank" rel="noreferrer">{s.publisher||'Source'}</a> — {dataText(s.supports)}</li>)}</ul><p className="small text-secondary">{dataText(review.notes)}</p></Card>
 {archive && (archive.architecture?.text || archive.ritualsAndFestivals?.text) && <Card title="Architecture and festivals from the original research archive"><p className="small text-secondary">Additional draft material; not independently checked during this source review.</p>{archive.architecture?.text&&<p><strong>Architecture:</strong> {archive.architecture.text}</p>}{archive.ritualsAndFestivals?.text&&<p><strong>Rituals and festivals:</strong> {archive.ritualsAndFestivals.text}</p>}</Card>}
 <Card title="Explore transport"><p>External transport searches; not confirmed tickets or schedules.</p><div className="d-flex flex-wrap gap-2">{getTransportProviderLinks({origin:'your starting location',destination:destination.name,date:'your travel date'}).map(item=><a className="btn btn-outline-forest" href={item.href} key={item.id} target="_blank" rel="noreferrer">{item.label}</a>)}</div><Link className="btn btn-forest mt-3" to={`/planner?destination=${encodeURIComponent(destination.id)}`}>Add this place to My Trip Plan</Link></Card>
 </section>
}
