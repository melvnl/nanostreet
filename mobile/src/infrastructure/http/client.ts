import Constants from 'expo-constants';

/** Longer than the backend needs when a provider is not answering. */
const TIMEOUT_MS = 20_000;

/** In development, the backend runs on the computer that serves the app to the phone. */
const developmentHost = Constants.expoConfig?.hostUri?.split(':')[0] ?? 'localhost';
const API_URL = process.env.EXPO_PUBLIC_API_URL ?? `http://${developmentHost}:8000`;

const CANNOT_CONNECT =
  "We can't connect to NanoStreet right now. Check your internet connection and try again.";
const TOO_SLOW = 'NanoStreet is taking too long to respond. Try again in a moment.';
const SERVER_PROBLEM = 'Something went wrong on our side. Try again in a moment.';

/** Its message is shown to the user, so it never holds an address, status code or stack trace. */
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
  } catch (error) {
    logForDeveloper(method, path, error);
    throw new HttpError(timeout.signal.aborted ? TOO_SLOW : CANNOT_CONNECT);
  } finally {
    clearTimeout(timer);
  }

  const payload = parseJson(text);
  if (!response.ok) {
    // Only our backend sends a code. Without one, the message may come from a proxy or a crash.
    if (payload?.code) {
      throw new HttpError(payload.message, payload.code);
    }
    logForDeveloper(method, path, `status ${response.status}`);
    throw new HttpError(SERVER_PROBLEM);
  }
  if (payload === null && response.status !== 204) {
    logForDeveloper(method, path, 'unreadable answer');
    throw new HttpError(SERVER_PROBLEM);
  }
  return payload;
}

/** Appears in the Expo terminal. Release builds log nothing. */
function logForDeveloper(method: string, path: string, reason: unknown) {
  if (__DEV__) {
    console.log(`${method} ${API_URL}${path} failed: ${reason}`);
  }
}

function parseJson(text: string) {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}
