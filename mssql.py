import pyodbc

# ── put your credentials here ────────────────
SERVER   = "localhost"        # or "host\\INSTANCENAME"
PORT     = 1433
DATABASE = "your_database"
USERNAME = "your_username"
PASSWORD = "your_password"
DRIVER   = "ODBC Driver 17 for SQL Server"
# ─────────────────────────────────────────────

def check_and_connect():
    print("=" * 50)
    print("        SQL Server Credential Checker")
    print("=" * 50)
    print(f"  Server   : {SERVER}:{PORT}")
    print(f"  Database : {DATABASE}")
    print(f"  Username : {USERNAME}")
    print(f"  Password : {'*' * len(PASSWORD)}")
    print("=" * 50)

    conn_str = (
        f"DRIVER={{{DRIVER}}};"
        f"SERVER={SERVER},{PORT};"
        f"DATABASE={DATABASE};"
        f"UID={USERNAME};"
        f"PWD={PASSWORD};"
        "Timeout=5;"
    )

    try:
        # Step 1 — Connect
        print("\n[1] Connecting to SQL Server...")
        conn = pyodbc.connect(conn_str)
        print(f"    ✅ Connection established")

        # Step 2 — Server version
        print("\n[2] Fetching server info...")
        cursor = conn.cursor()
        cursor.execute("SELECT @@VERSION")
        version = cursor.fetchone()[0].split("\n")[0].strip()
        print(f"    ✅ Server version : {version}")

        # Step 3 — Current user
        print("\n[3] Checking logged-in user...")
        cursor.execute("SELECT SYSTEM_USER, USER_NAME(), DB_NAME()")
        row = cursor.fetchone()
        print(f"    ✅ System user    : {row[0]}")
        print(f"    ✅ DB user        : {row[1]}")
        print(f"    ✅ Database       : {row[2]}")

        # Step 4 — List tables
        print("\n[4] Fetching tables in database...")
        cursor.execute("""
            SELECT TABLE_NAME
            FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
        """)
        tables = cursor.fetchall()
        if tables:
            for i, t in enumerate(tables, 1):
                print(f"    {i}) {t[0]}")
        else:
            print("    (no tables found)")

        print("\n" + "=" * 50)
        print("  ✅ ALL CHECKS PASSED — credentials valid!")
        print("=" * 50)

        # Launch interactive shell
        start_shell(conn, cursor)

    except pyodbc.InterfaceError as e:
        print(f"\n  ❌ DRIVER ERROR")
        print(f"     Reason : {e}")
        print(f"     Fix    : Install ODBC Driver 17 for SQL Server")
        print(f"              https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server")

    except pyodbc.OperationalError as e:
        print(f"\n  ❌ CONNECTION FAILED")
        print(f"     Reason : {e}")
        print(f"     Fix    : Check SERVER name, PORT and firewall")

    except pyodbc.ProgrammingError as e:
        print(f"\n  ❌ AUTHENTICATION FAILED")
        print(f"     Reason : {e}")
        print(f"     Fix    : Check USERNAME, PASSWORD and DATABASE name")

    except Exception as e:
        print(f"\n  ❌ UNEXPECTED ERROR : {e}")


def start_shell(conn, cursor):
    print("\n  🔗 Connected! Type SQL queries or commands below.")
    print("  Type 'help' for available commands.")
    print("  Type 'exit' or 'quit' to disconnect.\n")

    while True:
        try:
            cmd = input("mssql> ").strip()

            if not cmd:
                continue

            # exit
            if cmd.lower() in ("exit", "quit"):
                print("👋 Disconnected from SQL Server.")
                cursor.close()
                conn.close()
                break

            # help menu
            elif cmd.lower() == "help":
                print("""
  ── Shell commands ───────────────────────────
  tables               → list all tables
  databases            → list all databases
  users                → list all users
  columns <tablename>  → show columns of a table
  clear                → clear the screen
  exit / quit          → disconnect

  ── SQL queries ──────────────────────────────
  Any valid SQL query  → executed directly
  Example:
    SELECT TOP 5 * FROM your_table
    INSERT INTO your_table (col) VALUES ('val')
    UPDATE your_table SET col='val' WHERE id=1
    DELETE FROM your_table WHERE id=1
""")

            elif cmd.lower() == "clear":
                print("\033[H\033[J", end="")

            # built-in shortcuts
            elif cmd.lower() == "tables":
                cursor.execute("""
                    SELECT TABLE_NAME
                    FROM INFORMATION_SCHEMA.TABLES
                    WHERE TABLE_TYPE = 'BASE TABLE'
                    ORDER BY TABLE_NAME
                """)
                rows = cursor.fetchall()
                if rows:
                    print(f"\n  {'#':<5} {'Table Name'}")
                    print(f"  {'-'*5} {'-'*30}")
                    for i, r in enumerate(rows, 1):
                        print(f"  {i:<5} {r[0]}")
                else:
                    print("  (no tables found)")
                print()

            elif cmd.lower() == "databases":
                cursor.execute("SELECT name FROM sys.databases ORDER BY name")
                rows = cursor.fetchall()
                print(f"\n  {'#':<5} {'Database Name'}")
                print(f"  {'-'*5} {'-'*30}")
                for i, r in enumerate(rows, 1):
                    print(f"  {i:<5} {r[0]}")
                print()

            elif cmd.lower() == "users":
                cursor.execute("SELECT name, type_desc, create_date FROM sys.database_principals WHERE type IN ('S','U') ORDER BY name")
                rows = cursor.fetchall()
                print(f"\n  {'Name':<25} {'Type':<20} {'Created'}")
                print(f"  {'-'*25} {'-'*20} {'-'*20}")
                for r in rows:
                    print(f"  {r[0]:<25} {r[1]:<20} {str(r[2])[:10]}")
                print()

            elif cmd.lower().startswith("columns "):
                table = cmd.split(" ", 1)[1].strip()
                cursor.execute(f"""
                    SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
                    FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_NAME = ?
                    ORDER BY ORDINAL_POSITION
                """, table)
                rows = cursor.fetchall()
                if rows:
                    print(f"\n  {'Column':<25} {'Type':<15} {'Nullable'}")
                    print(f"  {'-'*25} {'-'*15} {'-'*10}")
                    for r in rows:
                        print(f"  {r[0]:<25} {r[1]:<15} {r[2]}")
                else:
                    print(f"  Table '{table}' not found or has no columns")
                print()

            else:
                # run raw SQL
                cursor.execute(cmd)

                if cursor.description:
                    # SELECT — show results
                    cols = [col[0] for col in cursor.description]
                    rows = cursor.fetchall()

                    if rows:
                        col_widths = [max(len(str(c)), max(len(str(r[i])) for r in rows)) for i, c in enumerate(cols)]
                        header = "  " + "  ".join(str(c).ljust(col_widths[i]) for i, c in enumerate(cols))
                        divider = "  " + "  ".join("-" * w for w in col_widths)
                        print(f"\n{header}")
                        print(divider)
                        for row in rows:
                            print("  " + "  ".join(str(v).ljust(col_widths[i]) for i, v in enumerate(row)))
                        print(f"\n  ({len(rows)} row{'s' if len(rows) != 1 else ''} returned)\n")
                    else:
                        print("  (no rows returned)\n")
                else:
                    # INSERT / UPDATE / DELETE
                    conn.commit()
                    print(f"  ✅ Query executed. Rows affected: {cursor.rowcount}\n")

        except KeyboardInterrupt:
            print("\n👋 Disconnected from SQL Server.")
            cursor.close()
            conn.close()
            break

        except Exception as e:
            print(f"  ❌ Error: {e}\n")


if __name__ == "__main__":
    check_and_connect()
