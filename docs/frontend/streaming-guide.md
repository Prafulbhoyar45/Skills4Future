# Streaming Guide (SSE)

- **`services/sseClient.ts`** POSTs to `/chat/stream` and parses the `text/event-stream` body
  (EventSource can't POST). Emits typed events (open/token/metadata/citations/confidence/cost/done/
  error) and supports **cancellation** via AbortController.
- **`hooks/useChatStream.ts`** accumulates the stream into render state (answer text, citations,
  confidence, outcome). It contains NO AI logic — it only assembles server-streamed values.
- **`ChatView`** renders the live token stream (typing indicator until first token), commits the
  assistant turn on `done`, and shows citations/confidence/feedback from the API. Abstentions render
  their safe message with no citations.
