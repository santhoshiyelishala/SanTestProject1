import redis

# ── put your credentials here ────────────────
HOST     = "localhost"
PORT     = 6379
USERNAME = "myuser"         # your Redis ACL username
PASSWORD = "12345"  # your Redis password
DB       = 0
# ─────────────────────────────────────────────

def check_and_connect():
    print("=" * 45)
    print("       Redis Credential Checker")
    print("=" * 45)
    print(f"  Host     : {HOST}:{PORT}")
    print(f"  Username : {USERNAME}")
    print(f"  Password : {'*' * len(PASSWORD)}")
    print(f"  DB Index : {DB}")
    print("=" * 45)

    try:
        client = redis.Redis(
            host=HOST,
            port=PORT,
            username=USERNAME,
            password=PASSWORD,
            db=DB,
            socket_connect_timeout=5,
            decode_responses=True
        )

        # Step 1 — PING test
        print("\n[1] Testing connection (PING)...")
        ping = client.ping()
        print(f"    ✅ PING response : {ping}")

        # Step 2 — Auth check via WHOAMI
        print("\n[2] Checking logged-in user (WHOAMI)...")
        whoami = client.execute_command("ACL WHOAMI")
        print(f"    ✅ Logged in as  : {whoami}")

        # Step 3 — Server info
        print("\n[3] Fetching server info...")
        info = client.info("server")
        print(f"    ✅ Redis version : {info['redis_version']}")
        print(f"    ✅ OS            : {info['os']}")
        print(f"    ✅ Uptime (days) : {info['uptime_in_days']}")

        # Step 4 — Read/Write test
        print("\n[4] Testing read/write access...")
        client.set("credential_test_key", "hello_redis")
        value = client.get("credential_test_key")
        client.delete("credential_test_key")
        print(f"    ✅ Write & Read  : '{value}'")

        print("\n" + "=" * 45)
        print("  ✅ ALL CHECKS PASSED — credentials valid!")
        print("=" * 45)

        # ── connected — launch interactive shell ──
        start_shell(client)

    except redis.exceptions.AuthenticationError as e:
        print(f"\n  ❌ AUTHENTICATION FAILED")
        print(f"     Reason : {e}")
        print(f"     Fix    : Check your USERNAME and PASSWORD")

    except redis.exceptions.ConnectionError as e:
        print(f"\n  ❌ CONNECTION FAILED")
        print(f"     Reason : {e}")
        print(f"     Fix    : Make sure Redis is running")
        print(f"              Run: brew services start redis")

    except redis.exceptions.TimeoutError:
        print(f"\n  ❌ CONNECTION TIMED OUT")
        print(f"     Fix    : Check HOST, PORT and firewall settings")

    except Exception as e:
        print(f"\n  ❌ UNEXPECTED ERROR : {e}")


def start_shell(client):
    print("\n  🔗 Connected to Redis! Type commands below.")
    print("  Type 'help' to see available commands.")
    print("  Type 'exit' or 'quit' to disconnect.\n")

    while True:
        try:
            cmd = input("redis> ").strip()

            if not cmd:
                continue

            # exit
            if cmd.lower() in ("exit", "quit"):
                print("👋 Disconnected from Redis.")
                client.close()
                break

            # help menu
            elif cmd.lower() == "help":
                print("""
  ── String commands ──────────────────────────
  SET key value          → store a value
  GET key                → retrieve a value
  DEL key                → delete a key
  EXISTS key             → check if key exists
  EXPIRE key seconds     → set expiry on a key
  TTL key                → time left on a key

  ── Key commands ─────────────────────────────
  KEYS *                 → list all keys
  KEYS prefix:*          → list keys by pattern
  FLUSHDB                → delete all keys in DB ⚠️

  ── Server commands ──────────────────────────
  PING                   → check connection
  DBSIZE                 → number of keys in DB
  INFO                   → full server info
  WHOAMI                 → current logged-in user
  CLEAR                  → clear the screen

  ── Other ────────────────────────────────────
  exit / quit            → disconnect
""")

            # clear screen
            elif cmd.lower() == "clear":
                print("\033[H\033[J", end="")

            # ── built-in command handlers ──

            elif cmd.upper() == "PING":
                print(client.ping())

            elif cmd.upper() == "DBSIZE":
                print(f"Keys in DB: {client.dbsize()}")

            elif cmd.upper().startswith("SET "):
                parts = cmd.split(" ", 2)
                if len(parts) < 3:
                    print("  Usage: SET key value")
                else:
                    client.set(parts[1], parts[2])
                    print("OK")

            elif cmd.upper().startswith("GET "):
                parts = cmd.split(" ", 1)
                val = client.get(parts[1])
                print(val if val is not None else "(nil)")

            elif cmd.upper().startswith("DEL "):
                parts = cmd.split(" ", 1)
                result = client.delete(parts[1])
                print(f"(integer) {result}")

            elif cmd.upper().startswith("EXISTS "):
                parts = cmd.split(" ", 1)
                result = client.exists(parts[1])
                print(f"(integer) {result}")

            elif cmd.upper().startswith("EXPIRE "):
                parts = cmd.split(" ")
                if len(parts) < 3:
                    print("  Usage: EXPIRE key seconds")
                else:
                    result = client.expire(parts[1], int(parts[2]))
                    print(f"(integer) {result}")

            elif cmd.upper().startswith("TTL "):
                parts = cmd.split(" ", 1)
                print(f"(integer) {client.ttl(parts[1])}")

            elif cmd.upper().startswith("KEYS "):
                parts = cmd.split(" ", 1)
                keys = client.keys(parts[1])
                if keys:
                    for i, k in enumerate(keys, 1):
                        print(f"{i}) \"{k}\"")
                else:
                    print("(empty list)")

            elif cmd.upper() == "FLUSHDB":
                confirm = input("  ⚠️  This deletes ALL keys. Type YES to confirm: ")
                if confirm.strip() == "YES":
                    client.flushdb()
                    print("OK — all keys deleted")
                else:
                    print("Cancelled.")

            elif cmd.upper() == "INFO":
                info = client.info()
                for k, v in info.items():
                    print(f"  {k}: {v}")

            elif cmd.upper() == "WHOAMI":
                print(client.execute_command("ACL WHOAMI"))

            else:
                # fallback — try to execute raw command
                try:
                    parts = cmd.split()
                    result = client.execute_command(*parts)
                    print(result)
                except Exception as e:
                    print(f"  ❌ Error: {e}")

        except KeyboardInterrupt:
            print("\n👋 Disconnected from Redis.")
            client.close()
            break

        except Exception as e:
            print(f"  ❌ Error: {e}")


if __name__ == "__main__":
    check_and_connect()
