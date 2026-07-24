# Component Guide

- **Design system** (`components/ui/`): shadcn/ui + CVA + Tailwind tokens. Theme-aware via CSS
  variables (light/dark). Primitives: button, input, textarea, label, card, badge, table, tabs,
  tooltip, dialog, dropdown-menu, scroll-area, avatar, skeleton, spinner, separator, empty-state,
  status-indicator.
- **Composition:** presentational primitives → feature components (`features/*`) → route pages.
- **Accessibility built in:** focus-visible rings, ARIA labels, `sr-only` helpers, keyboard-first
  interactions (Radix primitives).
- **Chat components:** `ChatView` (container), `MessageBubble`, `MessageComposer`, `StreamingRenderer`
  (via `TypingIndicator`), `CitationCard`, `SourcePanel`, `ConfidenceIndicator`, `FeedbackControls`,
  `ConversationHistory` — all render API-provided values only.
