import { motion, useReducedMotion } from 'framer-motion';

export type StageKey = 'retrieve' | 'rerank' | 'judge' | 'remediate' | 'review';

const STAGE_LABELS: Record<StageKey, string> = {
  retrieve: 'Retrieve rules',
  rerank: 'Rerank clauses',
  judge: 'Judge obligations',
  remediate: 'Remediation options',
  review: 'Review gate',
};

const ORDER: StageKey[] = ['retrieve', 'rerank', 'judge', 'remediate', 'review'];

interface PipelineStagesProps {
  completedStages: Partial<Record<StageKey, string>>;
  activeStage: StageKey | null;
}

export function PipelineStages({ completedStages, activeStage }: PipelineStagesProps) {
  const reduced = useReducedMotion();

  return (
    <ol className="grid gap-2 sm:grid-cols-5" aria-label="Pipeline stages">
      {ORDER.map((stage) => {
        const detail = completedStages[stage];
        const isDone = Boolean(detail);
        const isActive = activeStage === stage;
        return (
          <motion.li
            key={stage}
            initial={reduced ? false : { opacity: 0.6, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: reduced ? 0 : 0.2 }}
            className={`rounded-lg border px-3 py-2.5 text-xs ${
              isDone
                ? 'border-sev-low/50 bg-sev-low/10 text-emerald-200'
                : isActive
                  ? 'border-primary/60 bg-primary/15 text-orange-200'
                  : 'border-border bg-surface text-muted'
            }`}
          >
            <div className="font-semibold">{STAGE_LABELS[stage]}</div>
            <div className="mt-0.5 truncate text-[11px] opacity-85">
              {detail ?? (isActive ? 'Running…' : 'Pending')}
            </div>
          </motion.li>
        );
      })}
    </ol>
  );
}
