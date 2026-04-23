import { Bot, User, AlertCircle, Loader2 } from 'lucide-react';
import clsx from 'clsx';
import ReactMarkdown from 'react-markdown';
import type { ConversationMessage, QueryResponse } from '../types';
import ExecutionPlanView from './ExecutionPlanView';
import ResultsDetail from './ResultsDetail';

interface Props {
  messages: ConversationMessage[];
}

export default function MessageList({ messages }: Props) {
  if (messages.length === 0) return null;

  return (
    <div className="space-y-4 py-4">
      {messages.map((msg) => (
        <MessageBubble key={msg.id} message={msg} />
      ))}
    </div>
  );
}

function MessageBubble({ message }: { message: ConversationMessage }) {
  const isUser = message.role === 'user';
  const isSystem = message.role === 'system';

  return (
    <div
      className={clsx(
        'flex gap-3 animate-slide-up',
        isUser ? 'justify-end' : 'justify-start',
      )}
    >
      {/* Avatar */}
      {!isUser && (
        <div
          className={clsx(
            'w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5',
            isSystem
              ? 'bg-red-500/10 text-red-400'
              : 'bg-gradient-to-br from-brand-500/20 to-purple-500/20 text-brand-400',
          )}
        >
          {isSystem ? <AlertCircle size={16} /> : <Bot size={16} />}
        </div>
      )}

      {/* Content */}
      <div
        className={clsx(
          'max-w-[85%] sm:max-w-[70%]',
          isUser && 'order-first',
        )}
      >
        <div
          className={clsx(
            'rounded-2xl px-4 py-3',
            isUser
              ? 'bg-brand-600 text-white rounded-br-md'
              : isSystem
                ? 'bg-red-500/10 border border-red-500/20 text-red-300 rounded-bl-md'
                : 'bg-[#12121a] border border-[#2a2a3a] text-gray-200 rounded-bl-md',
          )}
        >
          {message.isLoading ? (
            <div className="flex items-center gap-2 text-gray-400 py-1">
              <Loader2 size={16} className="animate-spin" />
              <span className="text-sm">Agents are working…</span>
            </div>
          ) : (
            <div className="prose-dark text-sm">
              <ReactMarkdown>{message.content}</ReactMarkdown>
            </div>
          )}
        </div>

        {/* Execution details (only for assistant messages with a response) */}
        {message.response && !message.isLoading && (
          <div className="mt-3 space-y-2">
            {message.response.plan && (
              <ExecutionPlanView plan={message.response.plan} />
            )}
            <ResultsDetail
              validationResults={message.response.validation_results}
              executionResults={message.response.execution_results}
            />
            <ResponseMeta response={message.response} />
          </div>
        )}

        {/* Timestamp */}
        <p className={clsx('text-[10px] mt-1 text-gray-600', isUser && 'text-right')}>
          {message.timestamp.toLocaleTimeString()}
        </p>
      </div>

      {/* User avatar */}
      {isUser && (
        <div className="w-8 h-8 rounded-lg bg-brand-600/30 flex items-center justify-center flex-shrink-0 mt-0.5 text-brand-300">
          <User size={16} />
        </div>
      )}
    </div>
  );
}

function ResponseMeta({ response }: { response: QueryResponse }) {
  return (
    <div className="flex items-center gap-3 px-1 text-[10px] text-gray-600">
      <span>Session: {response.session_id.slice(0, 8)}…</span>
      <span>Duration: {response.total_duration_ms.toFixed(0)}ms</span>
      {response.execution_results.length > 0 && (
        <span>
          Tasks: {response.execution_results.filter((e) => e.success).length}/
          {response.execution_results.length}
        </span>
      )}
    </div>
  );
}
