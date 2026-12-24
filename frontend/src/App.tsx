import { motion, useReducedMotion } from 'framer-motion';
import { useState } from 'react';
import { Sidebar } from './components/Sidebar';
import { AnalysePage } from './pages/AnalysePage';
import { MlPage } from './pages/MlPage';
import { ReviewPage } from './pages/ReviewPage';
import { RulesPage } from './pages/RulesPage';
import { ScanPage } from './pages/ScanPage';
import { SecurityPage } from './pages/SecurityPage';
import { SourcesPage } from './pages/SourcesPage';
import type { View } from './types';

export default function App() {
  const [view, setView] = useState<View>('rules');
  const reduced = useReducedMotion();

  return (
    <div className="flex min-h-screen bg-bg text-text">
      <Sidebar active={view} onSelect={setView} />
      <div className="flex min-h-screen flex-1 flex-col">
        <main className="mx-auto w-full max-w-5xl flex-1 px-8 py-8 pb-24">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-surface px-5 py-3">
            <p className="text-sm text-muted">
              Evidence-backed screening for Indian regulatory obligations.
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
            {view === 'rules' && <RulesPage />}
            {view === 'analyse' && <AnalysePage />}
            {view === 'sources' && <SourcesPage />}
            {view === 'ml' && <MlPage />}
            {view === 'scan' && <ScanPage />}
            {view === 'review' && <ReviewPage />}
            {view === 'security' && <SecurityPage />}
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
