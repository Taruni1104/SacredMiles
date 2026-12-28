import {Link} from 'react-router-dom';
import {useState,useEffect} from 'react';
import {draftResearch} from '../components/LegacyStory';
import {useSession} from '../storage.jsx';
import api,{apiError} from '../api.js';
export default function ResearchReviewPage(){
 const session=useSession(),[reports,setReports]=useState([]),[error,setError]=useState('');
 const load=()=>api.get('/api/admin/price-reports').then(r=>setReports(r.data)).catch(e=>setError(apiError(e)));
 useEffect(()=>{if(session?.role==='admin')load();},[session?.id,session?.role]);
 if(session?.role!=='admin')return <main className="container py-5"><h1>Administrator access required</h1><Link to="/login">Log in</Link></main>;
 async function review(id,status){try{await api.patch('/api/admin/price-reports/'+encodeURIComponent(id),{status});await load();}catch(e){setError(apiError(e));}}
 return <main className="container py-5"><p className="section-label">Research &amp; review</p><h1 className="display-5">Content and price-report review</h1><p>Original research archive remains draft and read-only. Reviewing a user report does not certify it as an official price.</p>{error&&<p className="alert alert-danger">{error}</p>}<h2 className="h3">User reports</h2>{reports.length?reports.map(r=><article className="card my-3" key={r.id}><div className="card-body"><h3 className="h5">{draftResearch[r.destinationId]?.name || r.destinationId}</h3><p>{r.category} · INR {r.amount} · {r.visitDate} · {r.status}</p><p>{r.notes}</p><div className="d-flex flex-wrap gap-2">{['reviewed','rejected','pending'].map(status=><button key={status} className="btn btn-outline-forest btn-sm" onClick={()=>review(r.id,status)}>{status}</button>)}</div></div></article>):<p>No price reports loaded.</p>}<h2 className="h3 mt-5">Destination research catalogue</h2><div className="row g-3">{Object.values(draftResearch).map(item=><div className="col-md-4" key={item.id}><article className="card h-100"><div className="card-body"><h3 className="h5">{item.name}</h3><p>{item.verificationStatus} · {item.sources?.length || 0} registered sources</p><Link to={'/destinations/'+item.id} className="btn btn-outline-forest">Review original research</Link></div></article></div>)}</div></main>
}
