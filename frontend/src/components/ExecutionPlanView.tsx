import { useState } from 'react';
import clsx from 'clsx';
import {
  ChevronDown,
  ChevronRight,
  CheckCircle2,
  XCircle,
  Clock,
  Loader2,
  ArrowRight,
} from 'lucide-react';
import type { ExecutionPlan, SubTask, TaskStatus, AgentRole } from '../types';

interface Props {
  plan: ExecutionPlan;
}

const STATUS_STYLES: Record<string, { bg: string; text: string; icon: typeof CheckCircle2 }> = {
  completed: { bg: 'bg-emerald-500/10', text: 'text-emerald-400', icon: CheckCircle2 },
  failed: { bg: 'bg-red-500/10', text: 'text-red-400', icon: XCircle },
  in_progress: { bg: 'bg-blue-500/10', text: 'text-blue-400', icon: Loader2 },
  pending: { bg: 'bg-gray-500/10', text: 'text-gray-500', icon: Clock },
  needs_retry: { bg: 'bg-amber-500/10', text: 'text-amber-400', icon: Clock },
};

const AGENT_BADGE: Record<string, string> = {
  planner: 'badge-purple',
  retriever: 'badge-blue',
  executor: 'badge-yellow',
  validator: 'badge-green',
};

export default function ExecutionPlanView({ plan }: Props) {
  const [isOpen, setIsOpen] = useState(true);

  return (
    <div className="glass-panel overflow-hidden animate-slide-up">
      {/* Header */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-4 py-3 hover:bg-white/[0.02] transition-colors"
      >
        <div className="flex items-center gap-2">
          {isOpen ? (
            <ChevronDown size={16} className="text-gray-500" />
          ) : (
            <ChevronRight size={16} className="text-gray-500" />
          )}
          <span className="text-sm font-medium text-gray-200">
            Execution Plan
          </span>
          <span className="text-xs text-gray-500">
            {plan.sub_tasks.length} sub-tasks
          </span>
        </div>
        <span className="text-xs text-gray-600 truncate max-w-[200px]">
          {plan.objective}
        </span>
      </button>

      {/* Sub-tasks */}
      {isOpen && (
        <div className="border-t border-[#1e1e2e] px-4 py-3 space-y-2">
          {plan.sub_tasks.map((task, i) => (
            <TaskRow key={task.id} task={task} index={i} />
          ))}
        </div>
      )}
    </div>
  );
}

function TaskRow({ task, index }: { task: SubTask; index: number }) {
  const [expanded, setExpanded] = useState(false);
  const style = STATUS_STYLES[task.status] ?? STATUS_STYLES.pending;
  const StatusIcon = style.icon;

  return (
    <div className="rounded-lg bg-[#0e0e16]/60 border border-[#1e1e2e]">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center gap-3 px-3 py-2.5 text-left hover:bg-white/[0.02] transition-colors rounded-lg"
      >
        <div className={clsx('p-1 rounded', style.bg)}>
          <StatusIcon size={14} className={style.text} />
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-xs text-gray-500 font-mono">{task.id}</span>
            <span className="text-sm text-gray-200 truncate">{task.title}</span>
          </div>
        </div>

        <span className={clsx('text-xs', AGENT_BADGE[task.agent] ?? 'badge')}>
          {task.agent}
        </span>

        {task.depends_on.length > 0 && (
          <span className="flex items-center gap-1 text-xs text-gray-600">
            <ArrowRight size={10} />
            {task.depends_on.join(', ')}
          </span>
        )}
      </button>

      {expanded && (
        <div className="px-3 pb-3 pt-1 border-t border-[#1e1e2e] text-sm text-gray-400">
          <p>{task.description}</p>
          {task.retry_count > 0 && (
            <p className="mt-1 text-amber-400 text-xs">
              Retried {task.retry_count} time{task.retry_count > 1 ? 's' : ''}
            </p>
          )}
          {task.error && (
            <p className="mt-1 text-red-400 text-xs">Error: {task.error}</p>
          )}
        </div>
      )}
    </div>
  );
}
