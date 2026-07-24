# Streaming Guide (SSE — AICD §5)

`POST /api/v1/chat/stream` returns `text/event-stream`. The stream **reuses `AIOrchestrator`
output**: the ChatUseCase runs the grounding pipeline to a complete, validated, cited
`AnswerResult`, and the SSE adapter emits the event sequence:

```
open → token* → metadata → citations → confidence → cost → done   (or: error)
```

- Citations/confidence are discrete events AFTER tokens (computed post-generation — AICD §5).
- Abstention streams its safe message + `done` with `outcome: "abstained"` and empty citations
  — never fabricated tokens.
- Heartbeats (`: keep-alive`) hold the connection; client disconnect stops the generator
  (graceful cancellation).
- Provider-native token streaming (adding `stream()` to the LLM provider port) is a future
  enhancement that slots into the adapter without router changes.
