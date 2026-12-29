import sys
from uuid import UUID

from .db import env, pool

if __name__ == "__main__":
    if env != "assessment":
        raise SystemExit("Assessment only")
    with pool.connection() as c:
        if not c.execute(
            "update jobs set fault=true where id=%s and status in ('queued','processing','retrying') and mode='simulation'",
            (UUID(sys.argv[1]),),
        ).rowcount:
            raise SystemExit("No active simulation")
