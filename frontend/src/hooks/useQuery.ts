import { useState, useCallback } from 'react';
import { submitQuery } from '../api/client';
import type { QueryResponse, ConversationMessage, PipelineStage } from '../types';

export function useQuerySubmit() {
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [stage, setStage] = useState<PipelineStage>('idle');
  const [currentResponse, setCurrentResponse] = useState<QueryResponse | null>(null);

  const send = useCallback(async (query: string, sessionId?: string) => {
    const userMsg: ConversationMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: query,
      timestamp: new Date(),
    };

    const loadingMsg: ConversationMessage = {
      id: crypto.randomUUID(),
      role: 'assistant',
      content: '',
      timestamp: new Date(),
      isLoading: true,
    };

    setMessages((prev) => [...prev, userMsg, loadingMsg]);
    setIsLoading(true);
    setStage('planning');

    // Simulate stage progression for UI feedback
    const stageTimer1 = setTimeout(() => setStage('retrieving'), 2000);
    const stageTimer2 = setTimeout(() => setStage('executing'), 5000);
    const stageTimer3 = setTimeout(() => setStage('validating'), 8000);
    const stageTimer4 = setTimeout(() => setStage('synthesizing'), 11000);

    try {
      const response = await submitQuery({
        query,
        session_id: sessionId,
      });

      clearTimeout(stageTimer1);
      clearTimeout(stageTimer2);
      clearTimeout(stageTimer3);
      clearTimeout(stageTimer4);

      setCurrentResponse(response);
      setStage('completed');

      setMessages((prev) =>
        prev.map((m) =>
          m.id === loadingMsg.id
            ? {
                ...m,
                content: response.answer,
                response,
                isLoading: false,
              }
            : m,
        ),
      );
    } catch (err) {
      clearTimeout(stageTimer1);
      clearTimeout(stageTimer2);
      clearTimeout(stageTimer3);
      clearTimeout(stageTimer4);

      setStage('error');

      const errorMessage = err instanceof Error ? err.message : 'An unexpected error occurred';
      setMessages((prev) =>
        prev.map((m) =>
          m.id === loadingMsg.id
            ? {
                ...m,
                role: 'system',
                content: `Error: ${errorMessage}`,
                isLoading: false,
              }
            : m,
        ),
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  const clearConversation = useCallback(() => {
    setMessages([]);
    setCurrentResponse(null);
    setStage('idle');
  }, []);

  return {
    messages,
    isLoading,
    stage,
    currentResponse,
    send,
    clearConversation,
  };
}
