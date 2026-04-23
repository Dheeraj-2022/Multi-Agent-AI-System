import { useState } from 'react';
import clsx from 'clsx';
import {
  ChevronDown,
  ChevronRight,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  BarChart3,
} from 'lucide-react';
import type { ValidationResult, ExecutionResult } from '../types';

interface Props {
  validationResults: ValidationResult[];
  executionResults: ExecutionResult[];
}

export default function ResultsDetail({ validationResults, executionResults }: Props) {
  const [openTab, setOpenTab] = useState<'validation' | 'execution'>('validation');
  const [isOpen, setIsOpen] = useState(false);

  if (validationResults.length === 0 && executionResults.length === 0) return null;

  const avgScore =
    validationResults.length > 0
      ? validationResults.reduce((a, v) => a + v.score, 0) / validationResults.length
      : 0;

  const passCount = validationResults.filter((v) => v.verdict === 'pass').length;
  const failCount = validationResults.filter((v) => v.verdict === 'fail').length;
  const totalDuration = executionResults.reduce((a, e) => a + e.duration_ms, 0);

  return (
    <div className="glass-panel overflow-hidden animate-slide-up">
      {/* Summary bar */}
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
            Results Detail
          </span>
        </div>
        <div className="flex items-center gap-3">
          <span className="badge-green text-xs">
            <CheckCircle2 size={11} className="mr-1" />
            {passCount} passed
          </span>
          {failCount > 0 && (
            <span className="badge-red text-xs">
              <XCircle size={11} className="mr-1" />
              {failCount} failed
            </span>
          )}
          <span className="text-xs text-gray-500">
            Score: {(avgScore * 100).toFixed(0)}%
          </span>
          <span className="text-xs text-gray-600">
            {totalDuration.toFixed(0)}ms
          </span>
        </div>
      </button>

      {isOpen && (
        <div className="border-t border-[#1e1e2e]">
          {/* Tab toggle */}
          <div className="flex border-b border-[#1e1e2e]">
            {(['validation', 'execution'] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setOpenTab(tab)}
                className={clsx(
                  'flex-1 px-4 py-2 text-xs font-medium capitalize transition-colors',
                  openTab === tab
                    ? 'text-brand-400 border-b-2 border-brand-500'
                    : 'text-gray-500 hover:text-gray-300',
                )}
              >
                {tab} ({tab === 'validation' ? validationResults.length : executionResults.length})
              </button>
            ))}
          </div>

          <div className="px-4 py-3 space-y-2 max-h-64 overflow-y-auto">
            {openTab === 'validation' &&
              validationResults.map((v, i) => (
                <ValidationCard key={i} result={v} />
              ))}
            {openTab === 'execution' &&
              executionResults.map((e, i) => (
                <ExecutionCard key={i} result={e} />
              ))}
          </div>
        </div>
      )}
    </div>
  );
}

function ValidationCard({ result }: { result: ValidationResult }) {
  const verdictStyle = {
    pass: 'badge-green',
    fail: 'badge-red',
    partial: 'badge-yellow',
  }[result.verdict];

  return (
    <div className="rounded-lg bg-[#0e0e16]/60 border border-[#1e1e2e] p-3 space-y-2">
      <div className="flex items-center justify-between">
        <span className="text-xs font-mono text-gray-500">{result.sub_task_id}</span>
        <div className="flex items-center gap-2">
          <span className={verdictStyle}>{result.verdict}</span>
          <ScoreBar score={result.score} />
        </div>
      </div>

      {result.issues.length > 0 && (
        <div>
          <p className="text-xs text-gray-500 mb-1">Issues:</p>
          <ul className="space-y-0.5">
            {result.issues.map((issue, i) => (
              <li key={i} className="text-xs text-red-400/80 flex items-start gap-1.5">
                <AlertTriangle size={11} className="mt-0.5 flex-shrink-0" />
                {issue}
              </li>
            ))}
          </ul>
        </div>
      )}

      {result.suggestions.length > 0 && (
        <div>
          <p className="text-xs text-gray-500 mb-1">Suggestions:</p>
          <ul className="space-y-0.5">
            {result.suggestions.map((s, i) => (
              <li key={i} className="text-xs text-blue-400/80">
                • {s}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function ExecutionCard({ result }: { result: ExecutionResult }) {
  return (
    <div className="rounded-lg bg-[#0e0e16]/60 border border-[#1e1e2e] p-3">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-mono text-gray-500">{result.sub_task_id}</span>
        <div className="flex items-center gap-2">
          {result.success ? (
            <span className="badge-green">success</span>
          ) : (
            <span className="badge-red">failed</span>
          )}
          <span className="text-xs text-gray-600">{result.duration_ms.toFixed(0)}ms</span>
        </div>
      </div>
      {result.error && (
        <p className="text-xs text-red-400 mt-1">Error: {result.error}</p>
      )}
      {result.output && (
        <pre className="text-xs text-gray-400 bg-[#08080d] rounded p-2 mt-1 overflow-x-auto max-h-32">
          {typeof result.output === 'string'
            ? result.output
            : JSON.stringify(result.output, null, 2)}
        </pre>
      )}
    </div>
  );
}

function ScoreBar({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  const color =
    score >= 0.8 ? 'bg-emerald-500' : score >= 0.5 ? 'bg-amber-500' : 'bg-red-500';

  return (
    <div className="flex items-center gap-1.5">
      <div className="w-16 h-1.5 rounded-full bg-[#1e1e2e] overflow-hidden">
        <div className={clsx('h-full rounded-full', color)} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-gray-500 w-8 text-right">{pct}%</span>
    </div>
  );
}
