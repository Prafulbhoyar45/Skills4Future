"""Service dependencies (LLD §12 DI).

Wires the AI orchestrator + business use-cases per request. Routers depend ONLY on these —
they never construct AI components themselves. The provider router/embedder are process
singletons (stateless); the orchestrator is built per request because it binds a request
session for retrieval.

Importing this module does NOT import LangGraph — the orchestrator (which does, lazily) is
only constructed when a chat request is served.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.ai.orchestrator import AIOrchestrator, build_orchestrator
from app.ai.providers import ProviderFactory, ProviderRouter
from app.ai.providers.base import EmbeddingProvider
from app.api.deps import SessionDep
from app.api.v1.dependencies.auth import PrincipalDep
from app.business.use_cases import ChatUseCase, FeedbackUseCase
from app.config import get_settings
from app.infrastructure.persistence.enums import ProviderType


@lru_cache(maxsize=1)
def get_provider_router() -> ProviderRouter:
    ai = get_settings().ai
    registry = ProviderFactory.build_registry()
    return ProviderRouter(
        registry,
        primary=ProviderType(ai.llm_provider),
        fallbacks=[ProviderType(p) for p in ai.fallback_providers],
    )


@lru_cache(maxsize=1)
def get_embedding_provider() -> EmbeddingProvider:
    from app.ai.providers import build_embedding_adapter

    return build_embedding_adapter(ProviderType(get_settings().ai.embedding_provider))


def get_orchestrator(session: SessionDep, principal: PrincipalDep) -> AIOrchestrator:
    """Build the request-scoped orchestrator (binds the session for retrieval).

    Depends on ``PrincipalDep`` so authentication runs FIRST — an unauthenticated request
    fails with 401 before any AI graph is constructed (no wasted work, defense-in-depth).
    ``principal`` is not otherwise used here (authorization is enforced on the route).
    """
    _ = principal
    return build_orchestrator(
        session,
        provider_router=get_provider_router(),
        embedding_provider=get_embedding_provider(),
    )


def get_chat_use_case(
    session: SessionDep,
    orchestrator: Annotated[AIOrchestrator, Depends(get_orchestrator)],
) -> ChatUseCase:
    return ChatUseCase(session, orchestrator)


def get_feedback_use_case(session: SessionDep) -> FeedbackUseCase:
    return FeedbackUseCase(session)


ChatUseCaseDep = Annotated[ChatUseCase, Depends(get_chat_use_case)]
FeedbackUseCaseDep = Annotated[FeedbackUseCase, Depends(get_feedback_use_case)]
