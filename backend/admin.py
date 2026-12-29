import os
import sys

import psycopg

if __name__ == "__main__":
    with psycopg.connect(os.environ["ADMIN_DATABASE_URL"]) as c:
        if (
            c.execute(
                "update users set role='admin' where email=%s returning id",
                (sys.argv[1].lower(),),
            ).fetchone()
            is None
        ):
            raise SystemExit("Register the account first")
        c.execute(
            "insert into security(event,request_id) values('admin_grant',gen_random_uuid()::text)"
        )
        c.execute(
            "delete from sessions where owner=(select id from users where email=%s)",
            (sys.argv[1].lower(),),
        )
    print("Promoted. Sign in again.")
