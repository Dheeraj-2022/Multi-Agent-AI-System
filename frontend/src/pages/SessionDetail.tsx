import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  ArrowLeft,
  Clock,
  CheckCircle2,
  XCircle,
  Loader2,
} from 'lucide-react';
import { getSession } from '../api/client';
import MemoryViewer from '../components/MemoryViewer';
import type { SessionInfo } from '../types';

export default function SessionDetail() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const [session, setSession] = useState<SessionInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!sessionId) return;
    setLoading(true);
    getSession(sessionId)
      .then(setSession)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [sessionId]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full text-gray-500">
        <Loader2 className="animate-spin mr-2" size={20} />
        Loading session…
      </div>
    );
  }

  if (error || !session) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-gray-500">
        <XCircle size={32} className="text-red-400 mb-2" />
        <p>{error ?? 'Session not found'}</p>
        <Link to="/" className="btn-ghost mt-4 text-sm">
          <ArrowLeft size={14} className="inline mr-1" />
          Back to Chat
        </Link>
      </div>
    );
  }

  const statusBadge =
    session.status === 'completed' ? (
      <span className="badge-green">
        <CheckCircle2 size={12} className="mr-1" />
        Completed
      </span>
    ) : session.status === 'failed' ? (
      <span className="badge-red">
        <XCircle size={12} className="mr-1" />
        Failed
      </span>
    ) : (
      <span className="badge-yellow">
        <Clock size={12} className="mr-1" />
        {session.status}
      </span>
    );

  return (
    <div className="h-full overflow-y-auto">
      <div className="max-w-3xl mx-auto px-6 py-6 space-y-6">
        {/* Back link */}
        <Link to="/" className="btn-ghost inline-flex items-center gap-1 text-sm">
          <ArrowLeft size={14} />
          Back
        </Link>

        {/* Session header */}
        <div className="glass-panel p-6">
          <div className="flex items-start justify-between mb-4">
            <div>
              <p className="text-xs text-gray-500 font-mono mb-1">{session.id}</p>
              <h1 className="text-lg font-semibold text-gray-100">{session.query}</h1>
            </div>
            {statusBadge}
          </div>

          <div className="flex gap-4 text-xs text-gray-500">
            <span className="flex items-center gap-1">
              <Clock size={12} />
              {new Date(session.created_at).toLocaleString()}
            </span>
            <span>{session.total_duration_ms.toFixed(0)}ms</span>
          </div>
        </div>

        {/* Answer */}
        {session.final_answer && (
          <div className="glass-panel p-6">
            <h2 className="text-sm font-medium text-gray-300 mb-3">Answer</h2>
            <div className="prose-dark text-sm whitespace-pre-wrap">
              {session.final_answer}
            </div>
          </div>
        )}

        {/* Memory */}
        <MemoryViewer sessionId={session.id} />
      </div>
    </div>
  );
}
