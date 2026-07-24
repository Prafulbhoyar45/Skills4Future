/** Token storage abstraction (HLD §4). Access token in memory + optional localStorage mirror.
 *  Refresh tokens live in HttpOnly cookies (server-set) — never touched by JS. */
const KEY = "s4f.access_token";
let memory: string | null = null;

export const tokenStorage = {
  get(): string | null {
    if (memory) return memory;
    if (typeof window !== "undefined") memory = window.localStorage.getItem(KEY);
    return memory;
  },
  set(token: string): void {
    memory = token;
    if (typeof window !== "undefined") window.localStorage.setItem(KEY, token);
  },
  clear(): void {
    memory = null;
    if (typeof window !== "undefined") window.localStorage.removeItem(KEY);
  },
};
