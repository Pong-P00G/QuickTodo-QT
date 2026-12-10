"""Create (or promote) an admin account for local dashboard testing.

Sign-in goes through Firebase, so this creates a Firebase email/password user
and mirrors it into the local ``users`` table with ``role=admin``.

    uv run python scripts/create_admin.py --email admin@example.com
    uv run python scripts/create_admin.py --email me@example.com --promote-only
    uv run python scripts/create_admin.py --email me@example.com --password 'S3cret!'

``--promote-only`` skips Firebase and expects the account to exist there
already (useful when the account was created in the Firebase console).
"""

import argparse
import asyncio
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from firebase_admin import auth as fb_auth  # noqa: E402
from sqlalchemy import select  # noqa: E402

from src.core.config import settings  # noqa: E402
from src.core.database import async_session, engine  # noqa: E402
from src.core.firebase import init_firebase  # noqa: E402
from src.models import User  # noqa: E402
from src.models.user import UserRoleEnum  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create or promote an admin user.")
    parser.add_argument("--email", required=True, help="Admin email address")
    parser.add_argument("--password", help="Password for a new Firebase user")
    parser.add_argument("--username", help="Display name stored on the user row")
    parser.add_argument(
        "--promote-only",
        action="store_true",
        help="Do not touch Firebase; promote an existing Firebase account",
    )
    return parser.parse_args()


def ensure_firebase_user(
    email: str, password: str | None, promote_only: bool
) -> tuple[str, str | None]:
    init_firebase()
    try:
        existing = fb_auth.get_user_by_email(email)
    except fb_auth.UserNotFoundError:
        if promote_only:
            raise SystemExit(
                f"No Firebase user for {email}. Create it in the Firebase console first."
            )
        if not password:
            raise SystemExit("A password is required to create a new Firebase user.")
        created = fb_auth.create_user(
            email=email,
            password=password,
            email_verified=True,
        )
        print(f"Firebase user created: {created.uid}")
        return created.uid, password

    if password and not promote_only:
        # Keep a rerun useful: the printed credentials must keep working.
        fb_auth.update_user(existing.uid, password=password, email_verified=True)
        applied = password
    else:
        applied = None
    print(f"Using existing Firebase user: {existing.uid}")
    return existing.uid, applied


async def promote(email: str, firebase_uid: str, username: str | None) -> User:
    async with async_session() as session:
        user = await session.scalar(select(User).where(User.firebase_uid == firebase_uid))
        if user is None:
            by_email = await session.scalar(select(User).where(User.email == email))
            if by_email is not None:
                raise SystemExit(
                    f"{email} already belongs to local user {by_email.user_id} with a "
                    "different firebase_uid; resolve that conflict first."
                )
            user = User(firebase_uid=firebase_uid, email=email, username=username)
            session.add(user)

        user.role = UserRoleEnum.ADMIN
        user.is_active = True
        user.is_verified = True
        if username:
            user.username = username

        await session.commit()
        await session.refresh(user)
        return user


async def main() -> None:
    args = parse_args()
    email = args.email.strip().lower()
    password = args.password or secrets.token_urlsafe(12)

    firebase_uid, applied_password = ensure_firebase_user(
        email, password, args.promote_only
    )
    user = await promote(email, firebase_uid, args.username)
    await engine.dispose()

    print("\nAdmin ready")
    print(f"  email:       {email}")
    if applied_password:
        print(f"  password:    {applied_password}")
    elif not args.promote_only:
        print("  password:    (unchanged — pass --password to set one)")
    print(f"  user_id:     {user.user_id}")
    print(f"  role:        {user.role.value}")
    print(f"  database:    {settings.database_url.rsplit('/', 1)[-1]}")


if __name__ == "__main__":
    asyncio.run(main())
