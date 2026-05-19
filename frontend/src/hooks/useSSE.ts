import { useState, useCallback, useRef } from 'react';

interface SSEState {
  isConnected: boolean;
  progress: string;
  error: string | null;
}

export function useSSE() {
  const [state, setState] = useState<SSEState>({
    isConnected: false,
    progress: '',
    error: null,
  });
  const abortRef = useRef<AbortController | null>(null);

  const connect = useCallback(
    async (
      url: string,
      body: object,
      onMessage: (data: any) => void,
      onComplete?: () => void
    ) => {
      abortRef.current = new AbortController();
      setState({ isConnected: true, progress: '连接中...', error: null });

      try {
        const resp = await fetch(url, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
          signal: abortRef.current.signal,
        });

        if (!resp.ok) {
          setState({ isConnected: false, progress: '', error: `请求失败: ${resp.status}` });
          return;
        }

        const reader = resp.body?.getReader();
        if (!reader) {
          setState({ isConnected: false, progress: '', error: '浏览器不支持SSE' });
          return;
        }

        setState({ isConnected: true, progress: '接收数据中...', error: null });
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6));
                onMessage(data);
              } catch { /* skip */ }
            }
          }
        }

        setState({ isConnected: false, progress: '完成', error: null });
        onComplete?.();
      } catch (err: any) {
        if (err.name === 'AbortError') {
          setState({ isConnected: false, progress: '已取消', error: null });
          return;
        }
        setState({ isConnected: false, progress: '', error: err.message });
      }
    },
    []
  );

  const disconnect = useCallback(() => {
    abortRef.current?.abort();
  }, []);

  return { ...state, connect, disconnect };
}
