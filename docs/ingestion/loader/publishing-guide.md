# Publishing Guide (Phase 3.2 §8)

`PublicationLoader.publish(kb_version)` is **gated** — it publishes ONLY when:
- all documents are **approved**;
- chunks + embeddings exist;
- **verification passes** (no orphans, dimensions consistent);
- no failures.

On success it sets the target version `is_active = True` and **archives** all previous versions
(`is_active = False`) — an immutable version swap (only the flag changes). The action is audited
(`knowledge.version.published`). The AI Runtime's retriever reads the active KB version, so newly
published knowledge is retrievable **with no code changes**.
