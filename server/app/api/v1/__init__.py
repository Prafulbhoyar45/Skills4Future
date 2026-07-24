"""Enterprise API Layer v1 (Phase 2.6, AICD §4).

Thin transport layer over the existing services (knowledge — Phase 2.4) and the AI runtime
(``AIOrchestrator`` — Phase 2.5). Routers marshal HTTP only; they contain NO AI logic, NO
retrieval, NO prompt building, NO direct pgvector access, and NO business rules (those live in
the AI orchestrator, knowledge services, and business use-cases).

Request flow (mandated): Authentication → Authorization → Validation → AIOrchestrator →
Persistence → Response.
"""
