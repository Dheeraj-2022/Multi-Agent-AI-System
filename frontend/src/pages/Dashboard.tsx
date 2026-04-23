import { useRef, useEffect } from 'react';
import { Bot, Sparkles, Zap, Shield, Brain } from 'lucide-react';
import QueryInput from '../components/QueryInput';
import AgentPipeline from '../components/AgentPipeline';
import MessageList from '../components/MessageList';
import MemoryViewer from '../components/MemoryViewer';
import { useQuerySubmit } from '../hooks/useQuery';

export default function Dashboard() {
  const { messages, isLoading, stage, currentResponse, send, clearConversation } =
    useQuerySubmit();

  const scrollRef = useRef<HTMLDivElement>(null);

  // Auto-scroll on new messages
  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: 'smooth',
    });
  }, [messages]);

  const hasMessages = messages.length > 0;

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <header className="flex-shrink-0 px-6 py-3 border-b border-[#1e1e2e] flex items-center justify-between">
        <div>
          <h1 className="text-base font-semibold text-gray-100">
            Multi-Agent AI System
          </h1>
          <p className="text-xs text-gray-500">
            Autonomous agents collaborate to answer complex queries
          </p>
        </div>
        {stage !== 'idle' && <AgentPipeline stage={stage} />}
      </header>

      {/* Chat area */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto px-6">
        {!hasMessages && <WelcomeScreen />}
        <div className="max-w-3xl mx-auto">
          <MessageList messages={messages} />

          {/* Memory viewer after conversation */}
          {currentResponse && stage === 'completed' && (
            <div className="mt-4 mb-4">
              <MemoryViewer sessionId={currentResponse.session_id} />
            </div>
          )}
        </div>
      </div>

      {/* Input */}
      <div className="flex-shrink-0 border-t border-[#1e1e2e] pt-3">
        <QueryInput
          onSubmit={send}
          isLoading={isLoading}
          onClear={clearConversation}
          hasMessages={hasMessages}
        />
      </div>
    </div>
  );
}

function WelcomeScreen() {
  return (
    <div className="flex flex-col items-center justify-center py-20 animate-fade-in">
      <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-brand-500 to-purple-600 flex items-center justify-center shadow-2xl shadow-brand-600/20 mb-6">
        <Bot size={32} className="text-white" />
      </div>

      <h2 className="text-2xl font-bold text-gray-100 mb-2">
        Multi-Agent AI System
      </h2>
      <p className="text-gray-500 text-sm mb-8 text-center max-w-md">
        Ask any complex question. Specialised AI agents will collaborate—
        planning, retrieving knowledge, executing tasks, and validating
        results—to deliver a comprehensive answer.
      </p>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 max-w-2xl">
        {[
          {
            icon: Sparkles,
            title: 'Planner',
            desc: 'Decomposes queries into sub-tasks',
            color: 'text-purple-400',
            bg: 'bg-purple-500/10',
          },
          {
            icon: Brain,
            title: 'Retriever',
            desc: 'Gathers knowledge from vector DB',
            color: 'text-blue-400',
            bg: 'bg-blue-500/10',
          },
          {
            icon: Zap,
            title: 'Executor',
            desc: 'Performs computation & reasoning',
            color: 'text-amber-400',
            bg: 'bg-amber-500/10',
          },
          {
            icon: Shield,
            title: 'Validator',
            desc: 'Quality checks all outputs',
            color: 'text-emerald-400',
            bg: 'bg-emerald-500/10',
          },
        ].map(({ icon: Icon, title, desc, color, bg }) => (
          <div key={title} className="glass-panel p-4 text-center">
            <div
              className={`w-10 h-10 mx-auto rounded-xl ${bg} flex items-center justify-center mb-2`}
            >
              <Icon size={20} className={color} />
            </div>
            <h3 className="text-sm font-medium text-gray-200 mb-1">{title}</h3>
            <p className="text-xs text-gray-500">{desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
