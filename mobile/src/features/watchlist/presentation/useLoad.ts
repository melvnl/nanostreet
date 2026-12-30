import { useFocusEffect } from 'expo-router';
import { useCallback, useRef, useState } from 'react';

import { HttpError } from '../../../infrastructure/http/client';

export type Loadable<T> =
  | { status: 'loading' }
  | { status: 'failed'; message: string }
  | { status: 'loaded'; data: T; refreshError: string | null };

/** Loads when the screen opens and again each time the user returns to it. */
export function useLoad<T>(load: () => Promise<T>) {
  const [state, setState] = useState<Loadable<T>>({ status: 'loading' });
  // Only the newest request may change the screen: an older answer can arrive later.
  const newestRequest = useRef(0);

  const reload = useCallback(async () => {
    const thisRequest = ++newestRequest.current;
    try {
      const data = await load();
      if (thisRequest === newestRequest.current) {
        setState({ status: 'loaded', data, refreshError: null });
      }
    } catch (error) {
      if (thisRequest === newestRequest.current) {
        const message = messageOf(error);
        setState((current) =>
          current.status === 'loaded'
            ? { ...current, refreshError: message }
            : { status: 'failed', message },
        );
      }
    }
  }, [load]);

  useFocusEffect(
    useCallback(() => {
      reload();
    }, [reload]),
  );

  const retry = () => {
    setState({ status: 'loading' });
    return reload();
  };

  /** Shows a change the backend has saved, and drops any answer requested before it. */
  const update = (change: (data: T) => T) => {
    newestRequest.current++;
    setState((current) =>
      current.status === 'loaded' ? { ...current, data: change(current.data) } : current,
    );
  };

  return { state, reload, retry, update };
}

export function messageOf(error: unknown): string {
  return error instanceof HttpError ? error.message : 'Something went wrong. Try again.';
}
