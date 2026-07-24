# Future Roadmap (post-RC1)

Extension points already designed in (no re-architecture needed):

| Capability | Where it plugs in |
|------------|-------------------|
| Additional languages | config + content + golden sets (OI-1) |
| Voice (STT/TTS) | provider adapters in front of the pipeline |
| WhatsApp / Email channels | channel adapters behind the API; reuse orchestrator + RBAC |
| OCR / Vision | ingestion parser stage + multimodal embeddings |
| Multi-agent workflows | additional governed LangGraph nodes |
| Multi-tenant | reserved `tenant_id` + RLS activation |
| Enterprise SSO | OIDC identity adapter (OI-6) |
| Provider-native token streaming | add `stream()` to the LLM provider port |
| Dedicated vector DB | swap behind the Retriever port (EDD §9 migration seam) |

Every extension inherits the grounded-or-abstain invariant and the 5-gate release pipeline.
