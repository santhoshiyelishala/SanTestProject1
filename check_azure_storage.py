#!/usr/bin/env python3
#pip install azure-storage-blob azure-storage-queue azure-data-tables azure-storage-file-share

import sys
import time

# ---------------------------------------------------------------------------
# CONFIGURATION – paste your connection string here
# ---------------------------------------------------------------------------
CONNECTION_STRING = "DefaultEndpointsProtocol=https;AccountName=<your-account>;AccountKey=<your-key>;EndpointSuffix=core.windows.net"
# ---------------------------------------------------------------------------


def print_header():
    print("=" * 55)
    print("   Azure Storage – Credential Checker")
    print("=" * 55)


def check_blob(conn_str: str):
    try:
        from azure.storage.blob import BlobServiceClient
        from azure.core.exceptions import HttpResponseError, ClientAuthenticationError

        print("\n📦  Blob Storage")
        start = time.time()
        client = BlobServiceClient.from_connection_string(conn_str)
        props = client.get_service_properties()
        containers = list(client.list_containers(max_results=5))
        elapsed = round((time.time() - start) * 1000, 1)

        print(f"    ✅ Connected  ({elapsed} ms)")
        print(f"    Containers   : {len(containers)} found", end="")
        if containers:
            print(" →", ", ".join(c['name'] for c in containers[:5]))
        else:
            print()
        return True

    except ClientAuthenticationError:
        print("    ❌ Authentication failed – check AccountKey")
    except HttpResponseError as e:
        print(f"    ❌ HTTP {e.status_code}: {e.reason}")
    except Exception as e:
        print(f"    ❌ {type(e).__name__}: {e}")
    return False


def check_queue(conn_str: str):
    try:
        from azure.storage.queue import QueueServiceClient
        from azure.core.exceptions import HttpResponseError, ClientAuthenticationError

        print("\n📬  Queue Storage")
        start = time.time()
        client = QueueServiceClient.from_connection_string(conn_str)
        queues = list(client.list_queues(max_results=5))
        elapsed = round((time.time() - start) * 1000, 1)

        print(f"    ✅ Connected  ({elapsed} ms)")
        print(f"    Queues       : {len(queues)} found", end="")
        if queues:
            print(" →", ", ".join(q['name'] for q in queues[:5]))
        else:
            print()
        return True

    except ClientAuthenticationError:
        print("    ❌ Authentication failed – check AccountKey")
    except HttpResponseError as e:
        print(f"    ❌ HTTP {e.status_code}: {e.reason}")
    except Exception as e:
        print(f"    ❌ {type(e).__name__}: {e}")
    return False


def check_table(conn_str: str):
    try:
        from azure.data.tables import TableServiceClient
        from azure.core.exceptions import HttpResponseError, ClientAuthenticationError

        print("\n📋  Table Storage")
        start = time.time()
        client = TableServiceClient.from_connection_string(conn_str)
        tables = list(client.list_tables(max_results=5))
        elapsed = round((time.time() - start) * 1000, 1)

        print(f"    ✅ Connected  ({elapsed} ms)")
        print(f"    Tables       : {len(tables)} found", end="")
        if tables:
            print(" →", ", ".join(t['name'] for t in tables[:5]))
        else:
            print()
        return True

    except ClientAuthenticationError:
        print("    ❌ Authentication failed – check AccountKey")
    except HttpResponseError as e:
        print(f"    ❌ HTTP {e.status_code}: {e.reason}")
    except Exception as e:
        print(f"    ❌ {type(e).__name__}: {e}")
    return False


def check_fileshare(conn_str: str):
    try:
        from azure.storage.fileshare import ShareServiceClient
        from azure.core.exceptions import HttpResponseError, ClientAuthenticationError

        print("\n📁  File Share Storage")
        start = time.time()
        client = ShareServiceClient.from_connection_string(conn_str)
        shares = list(client.list_shares(max_results=5))
        elapsed = round((time.time() - start) * 1000, 1)

        print(f"    ✅ Connected  ({elapsed} ms)")
        print(f"    File Shares  : {len(shares)} found", end="")
        if shares:
            print(" →", ", ".join(s['name'] for s in shares[:5]))
        else:
            print()
        return True

    except ClientAuthenticationError:
        print("    ❌ Authentication failed – check AccountKey")
    except HttpResponseError as e:
        print(f"    ❌ HTTP {e.status_code}: {e.reason}")
    except Exception as e:
        print(f"    ❌ {type(e).__name__}: {e}")
    return False


def parse_account_name(conn_str: str) -> str:
    for part in conn_str.split(";"):
        if part.startswith("AccountName="):
            return part.split("=", 1)[1]
    return "unknown"


if __name__ == "__main__":
    conn_str = sys.argv[1] if len(sys.argv) > 1 else CONNECTION_STRING

    # Check required packages
    missing = []
    try:
        import azure.storage.blob
    except ImportError:
        missing.append("azure-storage-blob")
    try:
        import azure.storage.queue
    except ImportError:
        missing.append("azure-storage-queue")
    try:
        import azure.data.tables
    except ImportError:
        missing.append("azure-data-tables")
    try:
        import azure.storage.fileshare
    except ImportError:
        missing.append("azure-storage-file-share")

    if missing:
        print("❌  Missing packages. Install with:")
        print(f"    pip install {' '.join(missing)}")
        sys.exit(1)

    print_header()
    print(f"\n🔑  Account : {parse_account_name(conn_str)}")
    print(f"    Testing all 4 storage services...\n" + "-" * 55)

    results = {
        "Blob"       : check_blob(conn_str),
        "Queue"      : check_queue(conn_str),
        "Table"      : check_table(conn_str),
        "File Share" : check_fileshare(conn_str),
    }

    print("\n" + "=" * 55)
    print("   SUMMARY")
    print("=" * 55)
    for service, ok in results.items():
        status = "✅ OK" if ok else "❌ FAILED"
        print(f"    {service:<15} {status}")

    overall = all(results.values())
    print("\n" + ("✅  All services reachable!" if overall else "⚠️   Some services failed – check above."))
    print()
    sys.exit(0 if overall else 1)
