import { motion, useReducedMotion } from 'framer-motion';
import { useState } from 'react';
import { Sidebar } from './components/Sidebar';
import { AnalysePage } from './pages/AnalysePage';
import { LoginPage, PROFILE_STORAGE_KEY } from './pages/LoginPage';
import { ReviewPage } from './pages/ReviewPage';
import { RulesPage } from './pages/RulesPage';
import { ScanPage } from './pages/ScanPage';
import type { OrgProfile, View } from './types';

function loadSavedProfile(): OrgProfile | null {
  try {
    const raw = localStorage.getItem(PROFILE_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as OrgProfile) : null;
  } catch {
    return null;
  }
}

export default function App() {
  const [orgProfile, setOrgProfile] = useState<OrgProfile | null>(loadSavedProfile);
  const [view, setView] = useState<View>(() => (loadSavedProfile() ? 'rules' : 'login'));
  const reduced = useReducedMotion();

  return (
    <div className="flex min-h-screen bg-bg text-text">
      <Sidebar active={view} onSelect={setView} />
      <div className="flex min-h-screen flex-1 flex-col">
        <main className="mx-auto w-full max-w-5xl flex-1 px-8 py-8 pb-24">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-surface px-5 py-3">
            <p className="text-sm text-muted">
              Evidence-backed screening for Indian regulatory obligations.
              {orgProfile && (
                <span className="ml-2 font-semibold text-primary">
                  · {orgProfile.legal_name} ({orgProfile.size_class}, {orgProfile.sector})
                </span>
              )}
            </p>
            <span className="rounded-full border border-primary/40 bg-primary/15 px-3 py-1 text-xs font-semibold text-primary">
              Human review required
            </span>
          </div>

          <motion.div
            key={view}
            initial={reduced ? false : { opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: reduced ? 0 : 0.18 }}
          >
            {view === 'login' && (
              <LoginPage
                initialProfile={orgProfile}
                onComplete={(profile) => {
                  setOrgProfile(profile);
                  setView('rules');
                }}
              />
            )}
            {view === 'rules' && <RulesPage orgProfile={orgProfile} />}
            {view === 'analyse' && <AnalysePage />}
            {view === 'scan' && <ScanPage />}
            {view === 'review' && <ReviewPage />}
          </motion.div>
        </main>
      </div>
      <footer
        role="contentinfo"
        className="fixed inset-x-0 bottom-0 z-10 border-t border-border bg-surface/95 px-6 py-3 text-center text-xs font-medium text-muted backdrop-blur"
      >
        Machine-generated. Not legal advice.
      </footer>
    </div>
  );
}
