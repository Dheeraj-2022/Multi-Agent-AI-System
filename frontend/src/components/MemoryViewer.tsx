import { useState, useEffect } from 'react';
import { Clock, Brain, Database, ChevronDown, ChevronRight } from 'lucide-react';
import clsx from 'clsx';
import { getSessionMemory } from '../api/client';
import type { SessionMemory, MemoryEntry } from '../types';

interface Props {
  sessionId: string;
}

export default function MemoryViewer({ sessionId }: Props) {
  const [memory, setMemory] = useState<SessionMemory | null>(null);
  const [loading, setLoading] = useState(false);
  const [isOpen, setIsOpen] = useState(false);

  useEffect(() => {
    if (!isOpen || memory) return;
    setLoading(true);
    getSessionMemory(sessionId)
      .then(setMemory)
      .catch(() => setMemory(null))
      .finally(() => setLoading(false));
  }, [isOpen, sessionId, memory]);

  return (
    <div className="glass-panel overflow-hidden animate-slide-up">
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
          <Brain size={14} className="text-purple-400" />
          <span className="text-sm font-medium text-gray-200">Memory</span>
        </div>
        <span className="text-xs text-gray-600">{sessionId.slice(0, 8)}…</span>
      </button>

      {isOpen && (
        <div className="border-t border-[#1e1e2e] px-4 py-3">
          {loading && (
            <p className="text-xs text-gray-500 animate-pulse">Loading…</p>
          )}

          {memory && (
            <div className="space-y-3">
              <MemorySection
                title="Short-term"
                icon={<Clock size={12} />}
                entries={memory.short_term}
              />
              <MemorySection
                title="Long-term"
                icon={<Database size={12} />}
                entries={memory.long_term}
              />
            </div>
          )}

          {!loading && !memory && (
            <p className="text-xs text-gray-500">No memory data available.</p>
          )}
        </div>
      )}
    </div>
  );
}

function MemorySection({
  title,
  icon,
  entries,
}: {
  title: string;
  icon: React.ReactNode;
  entries: MemoryEntry[];
}) {
  if (entries.length === 0) return null;

  return (
    <div>
      <div className="flex items-center gap-1.5 text-xs text-gray-400 mb-1.5">
        {icon}
        <span className="font-medium">{title}</span>
        <span className="text-gray-600">({entries.length})</span>
      </div>
      <div className="space-y-1 max-h-40 overflow-y-auto">
        {entries.map((entry) => (
          <div
            key={entry.id}
            className="flex items-start gap-2 text-xs px-2 py-1.5 rounded bg-[#0e0e16]/60"
          >
            <span
              className={clsx(
                'flex-shrink-0 font-mono px-1.5 py-0.5 rounded text-[10px]',
                entry.role === 'user'
                  ? 'bg-brand-500/10 text-brand-400'
                  : entry.role === 'agent'
                    ? 'bg-emerald-500/10 text-emerald-400'
                    : 'bg-gray-500/10 text-gray-500',
              )}
            >
              {entry.role}
            </span>
            <p className="text-gray-400 break-all line-clamp-2">
              {entry.content}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
