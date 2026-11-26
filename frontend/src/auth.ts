import {
  clearStoredSession,
  readStoredSession,
  setAuthToken,
  writeStoredSession,
} from './session';
import type { AuthSession } from './types';

export function readSession(): AuthSession | null {
  const session = readStoredSession();
  // 同步给 api 模块，保证后续请求带上 Authorization
  setAuthToken(session?.accessToken ?? null);
  return session;
}

export function saveSession(session: AuthSession): void {
  writeStoredSession(session);
  setAuthToken(session.accessToken);
}

export function clearSession(): void {
  clearStoredSession();
  setAuthToken(null);
}
