import { useState, useRef, useEffect, type FormEvent } from 'react';
import { Send, StopCircle, RotateCcw } from 'lucide-react';
import clsx from 'clsx';

interface Props {
  onSubmit: (query: string) => void;
  isLoading: boolean;
  onClear: () => void;
  hasMessages: boolean;
}

const SUGGESTIONS = [
  'What are the top 3 programming languages in 2025?',
  'Compare React, Vue, and Angular for enterprise projects',
  'Explain the architecture of a microservices system',
  'Suggest the best laptop under $1000 with performance analysis',
];

export default function QueryInput({ onSubmit, isLoading, onClear, hasMessages }: Props) {
  const [value, setValue] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea
  useEffect(() => {
    const el = textareaRef.current;
    if (el) {
      el.style.height = 'auto';
      el.style.height = Math.min(el.scrollHeight, 160) + 'px';
    }
  }, [value]);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const trimmed = value.trim();
    if (!trimmed || isLoading) return;
    onSubmit(trimmed);
    setValue('');
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="px-4 pb-4">
      {/* Suggestions (when no messages) */}
      {!hasMessages && (
        <div className="max-w-3xl mx-auto mb-4 grid grid-cols-1 sm:grid-cols-2 gap-2">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => onSubmit(s)}
              className="text-left text-sm text-gray-400 px-4 py-3 rounded-xl border border-[#2a2a3a] hover:border-brand-500/30 hover:text-gray-200 hover:bg-[#16162a]/50 transition-all duration-200"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="max-w-3xl mx-auto flex items-end gap-2"
      >
        {hasMessages && (
          <button
            type="button"
            onClick={onClear}
            title="New conversation"
            className="btn-ghost flex-shrink-0 mb-0.5"
          >
            <RotateCcw size={18} />
          </button>
        )}

        <div className="flex-1 relative">
          <textarea
            ref={textareaRef}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask anything… the agents will collaborate to answer"
            rows={1}
            className={clsx(
              'input-dark w-full pr-12 resize-none min-h-[48px]',
              isLoading && 'opacity-60',
            )}
            disabled={isLoading}
          />
          <button
            type="submit"
            disabled={!value.trim() || isLoading}
            className={clsx(
              'absolute right-2 bottom-2 p-2 rounded-lg transition-all',
              value.trim() && !isLoading
                ? 'text-brand-400 hover:bg-brand-500/10'
                : 'text-gray-600',
            )}
          >
            {isLoading ? (
              <StopCircle size={20} className="animate-pulse" />
            ) : (
              <Send size={20} />
            )}
          </button>
        </div>
      </form>

      <p className="text-center text-xs text-gray-600 mt-2">
        Multi-Agent AI System v1.0 — Planner → Retriever → Executor → Validator
      </p>
    </div>
  );
}
