"""Channel layer — lets non-web channels (WhatsApp, …) reuse the EXACT same AI pipeline. No channel
contains its own chatbot; each is a thin adapter over the orchestrator + persistence."""
