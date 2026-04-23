import { Activity } from 'lucide-react';
import clsx from 'clsx';
import { useHealth } from '../hooks/useHealth';

export default function HealthBadge() {
  const { isOnline, health } = useHealth();

  return (
    <button
      title={
        isOnline
          ? `Online – v${health?.version ?? '?'}`
          : 'Backend offline'
      }
      className={clsx(
        'w-10 h-10 flex items-center justify-center rounded-xl transition-all',
        isOnline
          ? 'text-emerald-400 hover:bg-emerald-500/10'
          : 'text-red-400 hover:bg-red-500/10 animate-pulse',
      )}
    >
      <Activity size={18} />
    </button>
  );
}
