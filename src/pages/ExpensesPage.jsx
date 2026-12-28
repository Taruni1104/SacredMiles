import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useSession, fetchSavedTrips } from '../storage.jsx';
export default function ExpensesPage(){
 const session=useSession(), [trips,setTrips]=useState([]), [error,setError]=useState(''), [loading,setLoading]=useState(true);
 useEffect(()=>{let active=true; if(!session){setLoading(false);return;} setLoading(true); fetchSavedTrips().then(items=>{if(active)setTrips(items);}).catch(e=>{if(active)setError(e.message);}).finally(()=>{if(active)setLoading(false);});return()=>{active=false;};},[session?.id]);
 return <main className="container py-5"><p className="section-label">Experience, accounted for</p><h1 className="display-5">Keep the memories. Stay mindful.</h1><p className="lead text-secondary">Record actual expenses in your account-backed journeys. Estimates and actual spending are kept separate.</p>{!session?<Link to="/login" className="btn btn-forest">Log in to track expenses</Link>:loading?<p role="status">Loading your journeys…</p>:error?<p role="alert" className="alert alert-danger">{error}</p>:trips.length?<div className="row g-3">{trips.map(trip=><div className="col-md-6" key={trip.id}><article className="card h-100 border-0 shadow-sm"><div className="card-body"><h2 className="h4">{trip.name}</h2><Link to={'/trips/'+encodeURIComponent(trip.id)+'#expenses'} className="btn btn-forest">Track actual expenses</Link></div></article></div>)}</div>:<p>No saved journeys. <Link to="/planner">Plan and save a trip</Link> first.</p>}</main>
}
