import Constants from 'expo-constants';

/** Longer than the backend needs when a provider is not answering. */
const TIMEOUT_MS = 20_000;

/** In development, the backend runs on the computer that serves the app to the phone. */
const developmentHost = Constants.expoConfig?.hostUri?.split(':')[0] ?? 'localhost';
const API_URL = process.env.EXPO_PUBLIC_API_URL ?? `http://${developmentHost}:8000`;

export class HttpError extends Error {
  constructor(
    message: string,
    /** The backend's error code, or null when the backend did not send one. */
    readonly code: string | null = null,
  ) {
    super(message);
  }
}

export async function request<T>(
  method: 'GET' | 'POST' | 'PUT' | 'DELETE',
  path: string,
  body?: object,
): Promise<T> {
  const timeout = new AbortController();
  const timer = setTimeout(() => timeout.abort(), TIMEOUT_MS);
  let response: Response;
  let text: string;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers: body && { 'Content-Type': 'application/json' },
      body: body && JSON.stringify(body),
      signal: timeout.signal,
    });
    text = await response.text();
  } catch {
    throw new HttpError(
      timeout.signal.aborted
        ? 'The NanoStreet server took too long to answer.'
        : `Could not reach the NanoStreet server at ${API_URL}.`,
    );
  } finally {
    clearTimeout(timer);
  }

  const payload = parseJson(text);
  if (!response.ok) {
    throw new HttpError(
      payload?.message ?? `The NanoStreet server answered with an error (${response.status}).`,
      payload?.code ?? null,
    );
  }
  if (payload === null && response.status !== 204) {
    throw new HttpError('The NanoStreet server sent an answer the app could not read.');
  }
  return payload;
}

function parseJson(text: string) {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}
