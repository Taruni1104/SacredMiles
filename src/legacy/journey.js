import { getSession } from '../storage.jsx';

const key = () => 'sacredmiles-active-plan:' + (getSession()?.id || 'guest');
export function rememberActivePlan(plan) {
  if (!plan || plan.schemaVersion !== 1 || !plan.planId) return;
  try { window.sessionStorage.setItem(key(), JSON.stringify(plan)); } catch {}
}
export function readActivePlan() {
  try {
    const plan = JSON.parse(window.sessionStorage.getItem(key()) || 'null');
    return plan?.schemaVersion === 1 && Array.isArray(plan.days) ? plan : null;
  } catch { return null; }
}
export function readActiveItinerary() {
  const plan = readActivePlan();
  const result = (plan?.days || []).map(day => {
    const leg = plan.legs?.find(item => item.sequence === day.day);
    // Only use actual road estimate when available; straight-line km is a scenario assumption.
    return {...day, travelDistanceKm: Number.isFinite(leg?.roadDistanceMeters) ? leg.roadDistanceMeters / 1000 : (leg?.straightLineDistanceKm || 0)};
  });
  result.planId = plan ? (getSession()?.id || 'guest') + ':' + plan.planId : '';
  return result;
}
