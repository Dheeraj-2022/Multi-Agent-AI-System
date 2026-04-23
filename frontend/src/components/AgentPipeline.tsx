import clsx from 'clsx';
import {
  ClipboardList,
  Search,
  Cpu,
  ShieldCheck,
  Layers,
  CheckCircle2,
  AlertCircle,
} from 'lucide-react';
import type { PipelineStage } from '../types';

interface Props {
  stage: PipelineStage;
}

const STEPS: {
  key: PipelineStage;
  label: string;
  icon: typeof ClipboardList;
}[] = [
  { key: 'planning', label: 'Planning', icon: ClipboardList },
  { key: 'retrieving', label: 'Retrieving', icon: Search },
  { key: 'executing', label: 'Executing', icon: Cpu },
  { key: 'validating', label: 'Validating', icon: ShieldCheck },
  { key: 'synthesizing', label: 'Synthesizing', icon: Layers },
];

function getStepStatus(
  step: PipelineStage,
  current: PipelineStage,
): 'done' | 'active' | 'upcoming' {
  if (current === 'completed' || current === 'error') return 'done';
  const idx = STEPS.findIndex((s) => s.key === step);
  const curIdx = STEPS.findIndex((s) => s.key === current);
  if (idx < curIdx) return 'done';
  if (idx === curIdx) return 'active';
  return 'upcoming';
}

export default function AgentPipeline({ stage }: Props) {
  if (stage === 'idle') return null;

  return (
    <div className="flex items-center justify-center gap-1 py-3 px-4 animate-fade-in">
      {STEPS.map(({ key, label, icon: Icon }, i) => {
        const status = getStepStatus(key, stage);
        return (
          <div key={key} className="flex items-center">
            <div
              className={clsx(
                'flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium transition-all duration-300',
                status === 'active' && 'bg-brand-600/20 text-brand-300 step-active',
                status === 'done' && 'bg-emerald-500/10 text-emerald-400',
                status === 'upcoming' && 'bg-[#1a1a26] text-gray-600',
              )}
            >
              {status === 'done' ? (
                <CheckCircle2 size={13} />
              ) : status === 'active' ? (
                <Icon size={13} className="animate-pulse" />
              ) : (
                <Icon size={13} />
              )}
              <span className="hidden sm:inline">{label}</span>
            </div>
            {i < STEPS.length - 1 && (
              <div
                className={clsx(
                  'w-4 h-px mx-0.5',
                  status === 'done' ? 'bg-emerald-500/40' : 'bg-[#2a2a3a]',
                )}
              />
            )}
          </div>
        );
      })}

      {stage === 'completed' && (
        <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 ml-1">
          <CheckCircle2 size={13} />
          <span className="hidden sm:inline">Done</span>
        </div>
      )}
      {stage === 'error' && (
        <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium bg-red-500/10 text-red-400 ml-1">
          <AlertCircle size={13} />
          <span className="hidden sm:inline">Error</span>
        </div>
      )}
    </div>
  );
}
