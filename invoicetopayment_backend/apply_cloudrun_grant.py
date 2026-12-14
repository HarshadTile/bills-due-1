"""
Grant the Cloud Run VPC connector subnet access to the app MySQL user.

The Cloud Run serverless-vpc-connector routes container traffic through the
10.218.8.x subnet. The app user 'mahindra_i2p' must be explicitly granted
access FROM that subnet, otherwise MySQL returns:

    Access denied for user 'mahindra_i2p'@'10.218.8.196' (using password: YES)

Run this once as the MySQL root user, then redeploy from Jenkins — no code
changes are required.

Usage:
    python apply_cloudrun_grant.py

You will be prompted for the MySQL root password.
Alternatively pass it via env var to skip the prompt:
    MYSQL_ROOT_PASSWORD="1V2-or1U!fD#IyU!" python apply_cloudrun_grant.py
"""
import getpass
import os
import sys

try:
    import pymysql
except ImportError:
    print("PyMySQL is not installed. Run:  pip install pymysql")
    sys.exit(1)

# ── Connection settings ───────────────────────────────────────────────────────
HOST     = os.getenv("MYSQL_HOST",     "10.238.0.191")
PORT     = int(os.getenv("MYSQL_PORT", "3306"))
ROOT_USER = os.getenv("MYSQL_ROOT_USER", "root")

# App user that Cloud Run connects as (must match DATABASE_URL)
APP_USER     = os.getenv("APP_DB_USER",     "mahindra_i2p")
APP_PASSWORD = os.getenv("APP_DB_PASSWORD", "mahindra_i2p_pw")
APP_DATABASE = os.getenv("APP_DB_NAME",     "mahindra_i2p")

# Cloud Run VPC connector subnet — covers the full /24
CLOUDRUN_HOST_PATTERN = "10.218.8.%"
# ─────────────────────────────────────────────────────────────────────────────


def apply_grant(root_password: str) -> None:
    print(f"\nConnecting to MySQL at {HOST}:{PORT} as {ROOT_USER} ...")
    try:
        conn = pymysql.connect(
            host=HOST,
            port=PORT,
            user=ROOT_USER,
            password=root_password,
            connect_timeout=10,
        )
    except pymysql.err.OperationalError as exc:
        print(f"\nCannot connect to MySQL: {exc}")
        print("Check that HOST/PORT are reachable and the root credentials are correct.")
        sys.exit(1)

    try:
        with conn.cursor() as cur:
            # 1. Grant access from the Cloud Run VPC connector subnet
            grant_sql = (
                f"GRANT ALL PRIVILEGES ON `{APP_DATABASE}`.* "
                f"TO '{APP_USER}'@'{CLOUDRUN_HOST_PATTERN}' "
                f"IDENTIFIED BY '{APP_PASSWORD}'"
            )
            print(f"\nRunning: {grant_sql.replace(APP_PASSWORD, '***')}")
            cur.execute(grant_sql)

            # 2. Apply immediately
            cur.execute("FLUSH PRIVILEGES")

            # 3. Confirm
            cur.execute(f"SHOW GRANTS FOR '{APP_USER}'@'{CLOUDRUN_HOST_PATTERN}'")
            rows = cur.fetchall()

        conn.commit()
        print("\nGrant applied successfully. Current grants:")
        for row in rows:
            print(f"  {row[0]}")
        print(
            "\nDone. Redeploy the Cloud Run service from Jenkins — "
            "no code changes are needed."
        )
    except pymysql.err.OperationalError as exc:
        print(f"\nMySQL error while applying grant: {exc}")
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    root_password = os.getenv("MYSQL_ROOT_PASSWORD", "")
    if not root_password:
        try:
            root_password = getpass.getpass(
                f"MySQL root password for {ROOT_USER}@{HOST}: "
            )
        except KeyboardInterrupt:
            print("\nAborted.")
            sys.exit(0)

    if not root_password:
        print("No password supplied — aborting.")
        sys.exit(1)

    apply_grant(root_password)
