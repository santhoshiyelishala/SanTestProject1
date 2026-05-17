#!/usr/bin/env python3
#pip install pymongo

import sys
import time

# ---------------------------------------------------------------------------
# CONFIGURATION – fill in your credentials here
# ---------------------------------------------------------------------------
MONGO_URI = "mongodb://username:password@host:27017/"   # <-- edit this

# OR fill in the individual fields and the URI will be built for you:
HOST     = "localhost"
PORT     = 27017
USERNAME = "your_username"       # leave empty string "" if no auth
PASSWORD = "your_password"       # leave empty string "" if no auth
AUTH_DB  = "admin"               # authentication database (usually "admin")
DB_NAME  = "your_database"       # database you want to connect to

# Set to True to use the individual fields above instead of MONGO_URI
USE_INDIVIDUAL_FIELDS = False
# ---------------------------------------------------------------------------


def build_uri():
    if USERNAME and PASSWORD:
        return (
            f"mongodb://{USERNAME}:{PASSWORD}@{HOST}:{PORT}/"
            f"{DB_NAME}?authSource={AUTH_DB}"
        )
    return f"mongodb://{HOST}:{PORT}/{DB_NAME}"


def check_credentials(uri: str):
    try:
        from pymongo import MongoClient
        from pymongo.errors import (
            ConnectionFailure,
            OperationFailure,
            ServerSelectionTimeoutError,
            ConfigurationError,
        )
    except ImportError:
        print("❌  pymongo is not installed.")
        print("    Run:  pip install pymongo")
        sys.exit(1)

    print(f"\n🔍  Testing connection to MongoDB...")
    print(f"    URI : {uri}\n")

    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)

        # Force an actual network round-trip
        start = time.time()
        server_info = client.server_info()
        elapsed = round((time.time() - start) * 1000, 1)

        print("✅  CONNECTION SUCCESSFUL")
        print(f"    Server version : {server_info.get('version', 'unknown')}")
        print(f"    Round-trip     : {elapsed} ms")

        # List accessible databases
        try:
            db_list = client.list_database_names()
            print(f"    Databases      : {', '.join(db_list)}")
        except OperationFailure:
            print("    Databases      : (insufficient privileges to list)")

        client.close()
        return True

    except ConfigurationError as e:
        print("❌  CONFIGURATION ERROR")
        print(f"    {e}")

    except ServerSelectionTimeoutError:
        print("❌  CONNECTION FAILED – could not reach the server")
        print("    • Check that the host and port are correct")
        print("    • Check that mongod is running and accepting connections")
        print("    • Check firewall / network rules")

    except OperationFailure as e:
        code = e.details.get("code") if e.details else "?"
        print("❌  AUTHENTICATION FAILED")
        print(f"    Error code : {code}")
        print(f"    Message    : {e}")
        print("    • Double-check username, password, and authSource")

    except ConnectionFailure as e:
        print("❌  CONNECTION FAILURE")
        print(f"    {e}")

    except Exception as e:
        print(f"❌  UNEXPECTED ERROR: {type(e).__name__}: {e}")

    return False


if __name__ == "__main__":
    # Allow passing a URI as a command-line argument:
    #   python check_mongodb.py "mongodb://user:pass@host:27017/"
    if len(sys.argv) > 1:
        uri = sys.argv[1]
    elif USE_INDIVIDUAL_FIELDS:
        uri = build_uri()
    else:
        uri = MONGO_URI

    success = check_credentials(uri)
    sys.exit(0 if success else 1)
