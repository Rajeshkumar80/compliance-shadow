import { useState } from 'react';
import { Sidebar } from './components/Sidebar';
import { AnalysePage } from './pages/AnalysePage';
import { ReviewPage } from './pages/ReviewPage';
import { RulesPage } from './pages/RulesPage';
import { ScanPage } from './pages/ScanPage';
import type { View } from './types';

export default function App() {
  const [view, setView] = useState<View>('rules');

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      <Sidebar active={view} onSelect={setView} />
      <div className="flex min-h-screen flex-1 flex-col">
        <main className="mx-auto w-full max-w-5xl flex-1 px-8 py-8 pb-24">
          <div className="mb-6 flex items-center justify-between rounded-xl bg-gradient-to-r from-indigo-50 via-white to-emerald-50 px-5 py-3 ring-1 ring-slate-200">
            <p className="text-sm text-slate-600">
              Evidence-backed screening for Indian regulatory obligations.
            </p>
            <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-indigo-700 ring-1 ring-indigo-200">
              Human review required
            </span>
          </div>
          {view === 'rules' && <RulesPage />}
          {view === 'analyse' && <AnalysePage />}
          {view === 'scan' && <ScanPage />}
          {view === 'review' && <ReviewPage />}
        </main>
      </div>
      <footer
        role="contentinfo"
        className="fixed inset-x-0 bottom-0 z-10 border-t border-slate-200 bg-white/95 px-6 py-3 text-center text-xs font-medium text-slate-600 backdrop-blur"
      >
        Machine-generated. Not legal advice.
      </footer>
    </div>
  );
}
