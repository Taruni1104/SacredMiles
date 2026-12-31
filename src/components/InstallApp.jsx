import { useEffect, useState } from "react";
import { Download, Smartphone } from "lucide-react";

export default function InstallApp() {
  const [prompt, setPrompt] = useState(null);
  const [installed, setInstalled] = useState(() => window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true);
  const [showInstructions, setShowInstructions] = useState(false);
  useEffect(() => {
    const before = event => { event.preventDefault(); setPrompt(event); };
    const after = () => { setInstalled(true); setPrompt(null); setShowInstructions(false); };
    window.addEventListener("beforeinstallprompt", before);
    window.addEventListener("appinstalled", after);
    return () => { window.removeEventListener("beforeinstallprompt", before); window.removeEventListener("appinstalled", after); };
  }, []);
  async function install() {
    if (!prompt) { setShowInstructions(value => !value); return; }
    try {
      await prompt.prompt();
      const choice = await prompt.userChoice;
      setPrompt(null);
      if (choice.outcome !== "accepted") setShowInstructions(true);
    } catch { setShowInstructions(true); }
  }
  if (installed) return <span className="small text-forest d-inline-flex align-items-center gap-1"><Smartphone size={16} aria-hidden="true" /> App mode</span>;
  return <div className="sacred-install position-relative">
    <button type="button" onClick={install} className="btn btn-outline-forest btn-sm text-nowrap" aria-expanded={showInstructions}><Download size={16} aria-hidden="true" /> Install app</button>
    {showInstructions && <div className="sacred-install-help card shadow border-0 p-3 mt-2" role="status">
      <strong>Keep SacredMiles on your home screen</strong>
      <p className="small text-secondary mb-2">Android: open in Chrome and choose Install app or Add to Home screen. iPhone/iPad: open in Safari, tap Share, then Add to Home Screen. Desktop: use your browser’s install option when available.</p>
      <p className="small mb-2">Public destination stories are available offline after the app has loaded online. Films, live journeys and account features need internet.</p>
      <button className="btn btn-sm btn-outline-forest" onClick={() => setShowInstructions(false)}>Got it</button>
    </div>}
  </div>;
}
