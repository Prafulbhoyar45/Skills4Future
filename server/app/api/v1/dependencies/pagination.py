"""Pagination dependency (AICD §3). Reuses the persistence pagination primitive."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Query

from app.infrastructure.persistence.repositories.query import Pagination


def pagination_params(
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    cursor: Annotated[str | None, Query()] = None,
) -> Pagination:
    return Pagination(limit=limit, cursor=cursor)


PaginationDep = Annotated[Pagination, Depends(pagination_params)]
