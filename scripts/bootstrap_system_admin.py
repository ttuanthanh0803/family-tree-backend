import argparse
import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.adapters.clients.security import PasswordHasherAdapter
from app.adapters.repository.unit_of_work import SqlAlchemyUnitOfWork
from app.core.errors import ApplicationError
from app.core.services import auth as auth_app
from app.infrastructure.arango import get_arango_db
from app.infrastructure.database import async_session_maker, engine


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create the initial system admin user."
    )
    parser.add_argument("--phone-number", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--full-name", default="System Admin")
    return parser.parse_args()


async def bootstrap_system_admin(args: argparse.Namespace) -> None:
    graph_db = await get_arango_db()
    async with async_session_maker() as session:
        uow = SqlAlchemyUnitOfWork(session, graph_db)
        user = await auth_app.create_system_admin(
            uow,
            PasswordHasherAdapter(),
            auth_app.CreateManagedUserInput(
                phone_number=args.phone_number,
                password=args.password,
                full_name=args.full_name,
                must_change_password=False,
            ),
        )
    print(
        f"Created system admin {user.id} "
        f"for {user.phone_number} ({user.full_name or 'Unnamed user'})"
    )


async def run(args: argparse.Namespace) -> int:
    try:
        await bootstrap_system_admin(args)
        return 0
    except ApplicationError as exc:
        print(f"Error: {exc.message}", file=sys.stderr)
        return 1
    finally:
        await engine.dispose()


def main() -> None:
    args = parse_args()
    raise SystemExit(asyncio.run(run(args)))


if __name__ == "__main__":
    main()
