# Connector Guide (Phase 3.1)

Every connector implements the 11-stage contract (`connectors/base.py`):

| Stage | Kind | Website connector |
|-------|------|-------------------|
| `discover` | source-specific | seed crawl state from the root URL |
| `crawl` | source-specific | BFS over the allowed domain (yields RawPage) |
| `download` | source-specific | fetch a single URL |
| `extract` | source-specific | strip boilerplate → content blocks |
| `clean` | shared (inherited) | remove residual boilerplate lines |
| `normalize` | shared | blocks → clean Markdown |
| `metadata` | shared | infer category/language/keywords/… |
| `checksum` | shared | sha256 of normalized content |
| `validate` | shared | UTF-8/size/markdown/metadata |
| `save` | shared | write the re-indexable bundle |

## Adding a connector (e.g. PDF)
1. Subclass `Connector` under `connectors/pdf/`.
2. Implement only the four source-specific stages (`discover`/`crawl`/`download`/`extract`).
3. Inherit the shared stages — the Pipeline drives it identically. No pipeline changes needed.

Placeholders exist for `pdf`, `docx`, `ppt` (raise `NotImplementedError` until their phase).
