#!/usr/bin/env python3

# 1. Java must be installed
#java -version

# 2. Install Python bridge
#pip install jaydebeapi JPype1

# 3. Download the JDBC driver JAR for your database (links below)


import sys
import time
import os
import re

# ---------------------------------------------------------------------------
# CONFIGURATION – fill in your JDBC details
# ---------------------------------------------------------------------------

# JDBC URL examples:
# PostgreSQL : jdbc:postgresql://host:5432/database
# MySQL      : jdbc:mysql://host:3306/database
# MSSQL      : jdbc:sqlserver://host:1433;databaseName=database
# Oracle     : jdbc:oracle:thin:@host:1521:SID
# SQLite     : jdbc:sqlite:/path/to/file.db

JDBC_URL  = "jdbc:postgresql://localhost:5432/mydb"
USERNAME  = "your_username"
PASSWORD  = "your_password"

# Path to the JDBC driver JAR file
# Download from the DB vendor and set the path here
DRIVER_JAR = "/path/to/driver.jar"

# JDBC driver class name (auto-detected from URL if left empty)
DRIVER_CLASS = ""

# ---------------------------------------------------------------------------

DRIVER_MAP = {
    "postgresql" : {
        "class"   : "org.postgresql.Driver",
        "name"    : "PostgreSQL",
        "jar_url" : "https://jdbc.postgresql.org/download/",
    },
    "mysql" : {
        "class"   : "com.mysql.cj.jdbc.Driver",
        "name"    : "MySQL",
        "jar_url" : "https://dev.mysql.com/downloads/connector/j/",
    },
    "mariadb" : {
        "class"   : "org.mariadb.jdbc.Driver",
        "name"    : "MariaDB",
        "jar_url" : "https://mariadb.com/downloads/connectors/",
    },
    "sqlserver" : {
        "class"   : "com.microsoft.sqlserver.jdbc.SQLServerDriver",
        "name"    : "SQL Server",
        "jar_url" : "https://learn.microsoft.com/en-us/sql/connect/jdbc/download-microsoft-jdbc-driver-for-sql-server",
    },
    "oracle" : {
        "class"   : "oracle.jdbc.OracleDriver",
        "name"    : "Oracle",
        "jar_url" : "https://www.oracle.com/database/technologies/appdev/jdbc-downloads.html",
    },
    "sqlite" : {
        "class"   : "org.sqlite.JDBC",
        "name"    : "SQLite",
        "jar_url" : "https://github.com/xerial/sqlite-jdbc/releases",
    },
    "h2" : {
        "class"   : "org.h2.Driver",
        "name"    : "H2",
        "jar_url" : "https://h2database.com/html/download.html",
    },
    "db2" : {
        "class"   : "com.ibm.db2.jcc.DB2Driver",
        "name"    : "IBM Db2",
        "jar_url" : "https://www.ibm.com/support/pages/db2-jdbc-driver-versions-and-downloads",
    },
}


def detect_driver(jdbc_url: str) -> dict | None:
    url_lower = jdbc_url.lower()
    for key, info in DRIVER_MAP.items():
        if f"jdbc:{key}" in url_lower:
            return info
    return None


def get_server_info(conn, jdbc_url: str) -> dict:
    info = {}
    url_lower = jdbc_url.lower()
    try:
        cur = conn.cursor()
        if "sqlite" in url_lower:
            cur.execute("SELECT sqlite_version();")
            info["version"] = "SQLite " + cur.fetchone()[0]
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name LIMIT 10;")
        elif "oracle" in url_lower:
            cur.execute("SELECT * FROM v$version WHERE banner LIKE 'Oracle%'")
            info["version"] = cur.fetchone()[0]
            cur.execute("SELECT table_name FROM user_tables WHERE ROWNUM <= 10 ORDER BY table_name")
        elif "sqlserver" in url_lower:
            cur.execute("SELECT @@VERSION")
            info["version"] = cur.fetchone()[0].split("\n")[0].strip()
            cur.execute("SELECT TOP 10 TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME")
        else:
            cur.execute("SELECT version();")
            info["version"] = cur.fetchone()[0].split(",")[0]
            cur.execute("SELECT current_user;")
            info["user"] = cur.fetchone()[0]
            cur.execute("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema NOT IN ('information_schema','pg_catalog','mysql','performance_schema','sys')
                ORDER BY table_name LIMIT 10
            """)
        info["tables"] = [row[0] for row in cur.fetchall()]
        cur.close()
    except Exception as e:
        info["error"] = str(e)
    return info


def check_java():
    import subprocess
    try:
        result = subprocess.run(["java", "-version"], capture_output=True, text=True)
        version_line = result.stderr.splitlines()[0] if result.stderr else result.stdout
        return True, version_line
    except FileNotFoundError:
        return False, None


def print_header(jdbc_url: str, driver_info: dict):
    masked_url = re.sub(r"password=[^;]+", "password=****", jdbc_url, flags=re.IGNORECASE)
    print("=" * 60)
    print("   JDBC – Credential Checker")
    print("=" * 60)
    print(f"\n🔌  Database  : {driver_info.get('name', 'Unknown')}")
    print(f"    JDBC URL  : {masked_url}")
    print(f"    Username  : {USERNAME or '(none)'}")
    print("-" * 60)


def main():
    jdbc_url     = JDBC_URL
    driver_jar   = DRIVER_JAR
    driver_class = DRIVER_CLASS

    # Auto-detect driver
    driver_info = detect_driver(jdbc_url)
    if not driver_info:
        print("⚠️  Could not auto-detect DB type from JDBC URL.")
        driver_info = {"name": "Unknown", "class": driver_class or ""}

    if not driver_class:
        driver_class = driver_info.get("class", "")

    print_header(jdbc_url, driver_info)

    # Check Java
    java_ok, java_version = check_java()
    if not java_ok:
        print("\n❌  Java is not installed or not in PATH.")
        print("    JDBC requires Java to run.")
        print("    Install from: https://adoptium.net/")
        sys.exit(1)
    print(f"\n☕  Java      : {java_version}")

    # Check JAR
    if not os.path.isfile(driver_jar):
        print(f"\n❌  Driver JAR not found: {driver_jar}")
        if driver_info.get("jar_url"):
            print(f"    Download from: {driver_info['jar_url']}")
        print(f"    Then set DRIVER_JAR = '/path/to/your-driver.jar'")
        sys.exit(1)
    print(f"    Driver JAR: {os.path.basename(driver_jar)} ✅")

    # Check JayDeBeApi
    try:
        import jaydebeapi
    except ImportError:
        print("\n❌  jaydebeapi not installed.")
        print("    Run: pip install jaydebeapi JPype1")
        sys.exit(1)

    # Connect
    print(f"\n🔍  Connecting...\n")
    try:
        start = time.time()
        conn  = jaydebeapi.connect(
            driver_class,
            jdbc_url,
            [USERNAME, PASSWORD] if USERNAME else [],
            driver_jar,
        )
        elapsed = round((time.time() - start) * 1000, 1)

        print(f"✅  CONNECTION SUCCESSFUL  ({elapsed} ms)")

        # Gather server info
        info = get_server_info(conn, jdbc_url)

        if "version" in info:
            print(f"    Server version : {info['version']}")
        if "user" in info:
            print(f"    Connected as   : {info['user']}")
        if "tables" in info:
            tables = info["tables"]
            print(f"    Tables found   : {len(tables)}", end="")
            if tables:
                print(" →", ", ".join(tables[:5]) + ("..." if len(tables) > 5 else ""))
            else:
                print(" (none)")
        if "error" in info:
            print(f"    ⚠️  Could not fetch metadata: {info['error']}")

        conn.close()
        return True

    except Exception as e:
        msg = str(e).lower()
        print(f"❌  CONNECTION FAILED")

        if "password" in msg or "authentication" in msg or "login failed" in msg:
            print("    • Wrong username or password")
        elif "database" in msg and ("not found" in msg or "unknown" in msg or "exist" in msg):
            print("    • Database does not exist – check the database name in JDBC URL")
        elif "connection refused" in msg or "connect" in msg:
            print("    • Connection refused – check host, port, and firewall")
        elif "class not found" in msg or "classnotfound" in msg:
            print(f"    • Driver class '{driver_class}' not found in JAR")
            print(f"    • Ensure the correct JAR is set in DRIVER_JAR")
        elif "ssl" in msg:
            print("    • SSL error – try appending '?sslmode=disable' to the URL")
        elif "timeout" in msg:
            print("    • Connection timed out – check host and network")
        else:
            print(f"    Details: {str(e)[:200]}")

        return False


if __name__ == "__main__":
    success = main()
    print()
    sys.exit(0 if success else 1)
