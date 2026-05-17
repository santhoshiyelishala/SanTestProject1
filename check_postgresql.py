#!/usr/bin/env python3
#pip3 install psycopg2-binary  

import sys
import time

# ---------------------------------------------------------------------------
# CONFIGURATION – fill in your credentials
# ---------------------------------------------------------------------------

# METHOD 1: Individual fields
HOST     = "localhost"
PORT     = 5432
DATABASE = "your_database"
USERNAME = "your_username"
PASSWORD = "your_password"
SSL_MODE = "prefer"   # disable | allow | prefer | require | verify-ca | verify-full

# METHOD 2: Connection URL
# Format: postgresql://username:password@host:port/database
CONNECTION_URL = ""   # e.g. "postgresql://user:pass@localhost:5432/mydb"
                      # leave empty to use individual fields above

# ---------------------------------------------------------------------------


def build_url(host, port, database, username, password, sslmode):
    import urllib.parse
    pwd = urllib.parse.quote(password, safe="")
    usr = urllib.parse.quote(username, safe="")
    return f"postgresql://{usr}:{pwd}@{host}:{port}/{database}?sslmode={sslmode}"


def check_psycopg2(url: str, display_url: str):
    try:
        import psycopg2
        import psycopg2.extras
    except ImportError:
        return None   # not installed, try next driver

    print("\n🔌  Driver : psycopg2")
    try:
        start = time.time()
        conn  = psycopg2.connect(url, connect_timeout=10)
        elapsed = round((time.time() - start) * 1000, 1)
        cur   = conn.cursor()

        # Server info
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]

        # Current user & database
        cur.execute("SELECT current_user, current_database();")
        cur_user, cur_db = cur.fetchone()

        # List accessible tables in current schema
        cur.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            ORDER BY table_name
            LIMIT 10;
        """)
        tables = [row[0] for row in cur.fetchall()]

        # List all databases (may require superuser)
        try:
            cur.execute("SELECT datname FROM pg_database WHERE datistemplate = false ORDER BY datname;")
            databases = [row[0] for row in cur.fetchall()]
        except Exception:
            databases = ["(insufficient privileges)"]

        cur.close()
        conn.close()

        print(f"    ✅  CONNECTION SUCCESSFUL  ({elapsed} ms)")
        print(f"    Server version  : {version.split(',')[0]}")
        print(f"    Connected as    : {cur_user}")
        print(f"    Database        : {cur_db}")
        print(f"    Public tables   : {len(tables)}", end="")
        if tables:
            print(" →", ", ".join(tables[:5]) + ("..." if len(tables) > 5 else ""))
        else:
            print(" (no tables)")
        print(f"    Databases       :", ", ".join(databases[:5]))
        return True

    except psycopg2.OperationalError as e:
        msg = str(e).strip()
        print(f"    ❌  OPERATIONAL ERROR")
        _diagnose(msg)
    except psycopg2.Error as e:
        print(f"    ❌  {type(e).__name__}: {e}")
    return False


def check_psycopg3(url: str, display_url: str):
    try:
        import psycopg
    except ImportError:
        return None

    print("\n🔌  Driver : psycopg3")
    try:
        start = time.time()
        conn  = psycopg.connect(url, connect_timeout=10)
        elapsed = round((time.time() - start) * 1000, 1)

        version  = conn.execute("SELECT version();").fetchone()[0]
        cur_user, cur_db = conn.execute("SELECT current_user, current_database();").fetchone()
        tables   = [r[0] for r in conn.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema='public' ORDER BY table_name LIMIT 10;"
        ).fetchall()]

        conn.close()

        print(f"    ✅  CONNECTION SUCCESSFUL  ({elapsed} ms)")
        print(f"    Server version  : {version.split(',')[0]}")
        print(f"    Connected as    : {cur_user}")
        print(f"    Database        : {cur_db}")
        print(f"    Public tables   : {len(tables)}", end="")
        if tables:
            print(" →", ", ".join(tables[:5]) + ("..." if len(tables) > 5 else ""))
        else:
            print(" (no tables)")
        return True

    except Exception as e:
        msg = str(e).strip()
        print(f"    ❌  {type(e).__name__}")
        _diagnose(msg)
    return False


def check_sqlalchemy(url: str, display_url: str):
    try:
        from sqlalchemy import create_engine, text
    except ImportError:
        return None

    print("\n🔌  Driver : SQLAlchemy")
    # SQLAlchemy needs postgresql+psycopg2:// scheme
    sa_url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    try:
        start  = time.time()
        engine = create_engine(sa_url, connect_args={"connect_timeout": 10})
        with engine.connect() as conn:
            elapsed  = round((time.time() - start) * 1000, 1)
            version  = conn.execute(text("SELECT version();")).scalar()
            cur_user = conn.execute(text("SELECT current_user;")).scalar()
            cur_db   = conn.execute(text("SELECT current_database();")).scalar()
            tables   = [r[0] for r in conn.execute(text(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema='public' ORDER BY table_name LIMIT 10;"
            )).fetchall()]

        print(f"    ✅  CONNECTION SUCCESSFUL  ({elapsed} ms)")
        print(f"    Server version  : {version.split(',')[0]}")
        print(f"    Connected as    : {cur_user}")
        print(f"    Database        : {cur_db}")
        print(f"    Public tables   : {len(tables)}", end="")
        if tables:
            print(" →", ", ".join(tables[:5]) + ("..." if len(tables) > 5 else ""))
        else:
            print(" (no tables)")
        return True

    except Exception as e:
        msg = str(e).strip()
        print(f"    ❌  {type(e).__name__}")
        _diagnose(msg)
    return False


def _diagnose(msg: str):
    msg_lower = msg.lower()
    if "password authentication failed" in msg_lower:
        print("    • Wrong password")
    elif "role" in msg_lower and "does not exist" in msg_lower:
        print("    • Username does not exist")
    elif "database" in msg_lower and "does not exist" in msg_lower:
        print("    • Database does not exist")
    elif "connection refused" in msg_lower:
        print("    • Connection refused – PostgreSQL not running or wrong port")
    elif "timeout" in msg_lower or "timed out" in msg_lower:
        print("    • Connection timed out – check host/firewall")
    elif "ssl" in msg_lower:
        print("    • SSL error – try changing SSL_MODE to 'disable' or 'require'")
    elif "no pg_hba.conf entry" in msg_lower:
        print("    • Host not allowed in pg_hba.conf")
    else:
        print(f"    Details: {msg[:200]}")


if __name__ == "__main__":
    print("=" * 58)
    print("   PostgreSQL – Credential Checker")
    print("=" * 58)

    # Build connection URL
    if len(sys.argv) > 1:
        url = sys.argv[1]
    elif CONNECTION_URL.strip():
        url = CONNECTION_URL
    else:
        url = build_url(HOST, PORT, DATABASE, USERNAME, PASSWORD, SSL_MODE)

    # Masked URL for display
    import re
    display_url = re.sub(r":([^@]+)@", ":****@", url)

    print(f"\n🔍  URL  : {display_url}")
    print(f"    Host : {HOST}:{PORT}  |  DB : {DATABASE}  |  User : {USERNAME}\n")
    print("-" * 58)
    print("    Trying available drivers...\n")

    # Try drivers in order
    results = {}
    for name, fn in [
        ("psycopg2",    check_psycopg2),
        ("psycopg3",    check_psycopg3),
        ("sqlalchemy",  check_sqlalchemy),
    ]:
        result = fn(url, display_url)
        if result is None:
            print(f"\n🔌  Driver : {name}")
            print(f"    ⚠️  Not installed – skipping")
            results[name] = "not installed"
        else:
            results[name] = "✅ OK" if result else "❌ Failed"

    # Summary
    print("\n" + "=" * 58)
    print("   SUMMARY")
    print("=" * 58)
    for driver, status in results.items():
        print(f"    {driver:<15} {status}")

    # Install hint
    not_installed = [d for d, s in results.items() if s == "not installed"]
    if not_installed:
        pkgs = {"psycopg2": "psycopg2-binary", "psycopg3": "psycopg[binary]", "sqlalchemy": "sqlalchemy psycopg2-binary"}
        print("\n💡  To install missing drivers:")
        for d in not_installed:
            print(f"    pip install {pkgs[d]}")

    success = any(s == "✅ OK" for s in results.values())
    print()
    sys.exit(0 if success else 1)
