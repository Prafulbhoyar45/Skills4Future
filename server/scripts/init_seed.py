"""Idempotent platform initialization seeder (Phase init).

Reuses the EXISTING reference-data seeder (roles/permissions/RBAC/languages/config) and
adds default operator users (admin/trainer/student) with role assignments and password
credentials. Safe to run repeatedly — every insert checks existence first.

Password hashing uses stdlib PBKDF2-HMAC-SHA256 (no new dependency); the format is
``pbkdf2_sha256$<iters>$<salt_hex>$<hash_hex>`` so a future login endpoint can verify it.
Default users are LOCAL/dev accounts — rotate before any shared environment.
"""
from __future__ import annotations

import asyncio
import sys
import uuid

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from sqlalchemy import select

from app.infrastructure.persistence.engine import get_sessionmaker
from app.infrastructure.persistence.enums import RoleType
from app.infrastructure.persistence.models.identity import (
    AuthCredential,
    Role,
    User,
    UserRole,
)
from app.infrastructure.persistence.seeds.reference_data import seed_reference_data
from app.security.password import hash_password, verify_password

# (email, display_name, role, password) — stable uuid5 ids so minted tokens are stable.
DEFAULT_USERS = [
    ("admin@skills4future.local", "Default Administrator", RoleType.ADMINISTRATOR, "Admin123!"),
    ("trainer@skills4future.local", "Default Trainer", RoleType.TRAINER, "Trainer123!"),
    ("student@skills4future.local", "Default Student", RoleType.STUDENT, "Student123!"),
]


def _uid(email: str) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_DNS, f"skills4future-user:{email}")


async def seed_default_users(session) -> dict:  # type: ignore[no-untyped-def]
    """Create default users if absent; ensure each default credential matches the spec password.

    Idempotent: never creates duplicate users; only writes a credential when the stored hash does
    not already verify the specified password.
    """
    roles = {r.key: r for r in (await session.execute(select(Role))).scalars().all()}
    users_by_email = {
        u.email: u for u in (await session.execute(select(User))).scalars().all()
    }
    created, existed, creds_aligned = [], [], []
    for email, display, role_key, password in DEFAULT_USERS:
        user = users_by_email.get(email)
        if user is None:
            uid = _uid(email)
            user = User(id=uid, email=email, display_name=display, is_active=True)
            session.add(user)
            await session.flush()
            role = roles.get(role_key)
            if role is not None:
                session.add(UserRole(user_id=uid, role_id=role.id))
            session.add(AuthCredential(user_id=uid, password_hash=hash_password(password)))
            created.append((email, role_key.value, str(uid)))
            continue

        existed.append(email)
        # Align the credential to the spec password only if it doesn't already verify.
        cred = user.credential
        if cred is None:
            session.add(AuthCredential(user_id=user.id, password_hash=hash_password(password)))
            creds_aligned.append(email)
        elif not verify_password(password, cred.password_hash):
            cred.password_hash = hash_password(password)
            creds_aligned.append(email)
    await session.flush()
    return {"created": created, "existed": existed, "creds_aligned": creds_aligned}


async def main() -> None:
    factory = get_sessionmaker()
    async with factory() as session:
        await seed_reference_data(session)
        result = await seed_default_users(session)
        await session.commit()

    print("=== Seed complete ===")
    print("users created:", len(result["created"]))
    for email, role, uid in result["created"]:
        print(f"  + {email:32} {role:14} {uid}")
    print("users already present:", result["existed"])
    print("credentials aligned to spec password:", result["creds_aligned"])


if __name__ == "__main__":
    asyncio.run(main())
