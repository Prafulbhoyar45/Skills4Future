# State Guide

- **Server state:** TanStack Query (`hooks/use*`). Caching, retry, invalidation. Query keys in
  `lib/constants.ts` (single source). Mutations (feedback, register, transition) invalidate.
- **Client state:** Zustand stores — `authStore` (session/roles hint), `uiStore` (theme, sidebar).
  Token storage is abstracted (`store/tokenStorage.ts`): access token in memory + localStorage;
  refresh tokens stay in HttpOnly cookies (never touched by JS).
- **No duplicated business logic:** stores hold UI/session state only; all authoritative logic and
  validation remain on the backend. Optimistic UX (e.g. feedback "recorded") is confirmation only.
