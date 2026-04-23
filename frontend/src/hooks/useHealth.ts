import { useState, useEffect, useCallback } from 'react';
import { getHealth } from '../api/client';
import type { HealthResponse } from '../types';

export function useHealth(pollInterval = 30_000) {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [isOnline, setIsOnline] = useState(false);

  const check = useCallback(async () => {
    try {
      const h = await getHealth();
      setHealth(h);
      setIsOnline(true);
    } catch {
      setIsOnline(false);
      setHealth(null);
    }
  }, []);

  useEffect(() => {
    check();
    const id = setInterval(check, pollInterval);
    return () => clearInterval(id);
  }, [check, pollInterval]);

  return { health, isOnline, refresh: check };
}
