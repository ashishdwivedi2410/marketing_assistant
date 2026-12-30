// The logged-in session (token + user), kept in localStorage so a refresh keeps you signed in.
// Small on purpose: React's useSyncExternalStore is all it needs.
import { useSyncExternalStore } from "react";

const KEY = "marketing-driver.session";
const listeners = new Set();

function read() {
  try {
    return JSON.parse(localStorage.getItem(KEY)) || null;
  } catch {
    return null;
  }
}

let session = read();

function emit() {
  listeners.forEach((listener) => listener());
}

export const sessionStore = {
  get: () => session,
  set(next) {
    session = next;
    localStorage.setItem(KEY, JSON.stringify(next));
    emit();
  },
  clear() {
    session = null;
    localStorage.removeItem(KEY);
    emit();
  },
  subscribe(listener) {
    listeners.add(listener);
    return () => listeners.delete(listener);
  },
};

export function useSession() {
  return useSyncExternalStore(sessionStore.subscribe, sessionStore.get);
}
