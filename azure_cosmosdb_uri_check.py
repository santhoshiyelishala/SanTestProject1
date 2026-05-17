
#pip3 install azure-cosmos

from azure.cosmos import CosmosClient, exceptions

# ── put your Cosmos DB URI here ───────────────────
# Format: AccountEndpoint=https://xxx.documents.azure.com:443/;AccountKey=xxx==;
COSMOS_URI      = "AccountEndpoint=https://your-account.documents.azure.com:443/;AccountKey=your_key=="

# Optional: test a specific database and container
DATABASE_NAME   = "your_database_name"    # leave "" to skip
CONTAINER_NAME  = "your_container_name"   # leave "" to skip
# ─────────────────────────────────────────────────

def parse_uri(uri):
    """Parse endpoint and key from Cosmos DB URI connection string."""
    parts = {}
    for part in uri.split(";"):
        if "=" in part:
            key, _, value = part.partition("=")
            parts[key.strip()] = value.strip()
    endpoint = parts.get("AccountEndpoint", "")
    key      = parts.get("AccountKey", "")
    return endpoint, key

def check_cosmos_uri():
    print("=" * 55)
    print("    Azure Cosmos DB URI Credential Checker")
    print("=" * 55)

    # Parse URI
    endpoint, key = parse_uri(COSMOS_URI)

    if not endpoint or not key:
        print(f"\n  ❌ INVALID URI FORMAT")
        print(f"     Expected format:")
        print(f"     AccountEndpoint=https://xxx.documents.azure.com:443/;AccountKey=xxx==;")
        return False

    print(f"  Endpoint  : {endpoint}")
    print(f"  Key       : {'*' * 20}")
    print("=" * 55)

    try:
        # Step 1 — Connect using parsed credentials
        print("\n[1] Connecting to Cosmos DB...")
        client = CosmosClient(url=endpoint, credential=key)
        print(f"    ✅ Client created successfully")

        # Step 2 — List databases
        print("\n[2] Listing Databases...")
        databases = list(client.list_databases())
        if databases:
            print(f"    ✅ Databases found : {len(databases)}")
            for db in databases:
                print(f"       - {db['id']}")
        else:
            print(f"    ✅ Connection works — no databases found")

        # Step 3 — Access specific database
        if DATABASE_NAME:
            print(f"\n[3] Accessing database '{DATABASE_NAME}'...")
            db_client = client.get_database_client(DATABASE_NAME)
            db_props  = db_client.read()
            print(f"    ✅ Database ID     : {db_props['id']}")
            print(f"    ✅ Resource ID     : {db_props.get('_rid', 'N/A')}")

            # Step 4 — List containers
            print(f"\n[4] Listing Containers in '{DATABASE_NAME}'...")
            containers = list(db_client.list_containers())
            if containers:
                print(f"    ✅ Containers      : {len(containers)} found")
                for c in containers:
                    print(f"       - {c['id']}")
            else:
                print(f"    ✅ Database accessible — no containers found")

            # Step 5 — Query container
            if CONTAINER_NAME:
                print(f"\n[5] Querying container '{CONTAINER_NAME}'...")
                container_client = db_client.get_container_client(CONTAINER_NAME)
                container_props  = container_client.read()
                print(f"    ✅ Container ID    : {container_props['id']}")
                print(f"    ✅ Partition Key   : {container_props['partitionKey']['paths']}")

                items = list(container_client.query_items(
                    query="SELECT TOP 5 * FROM c",
                    enable_cross_partition_query=True
                ))
                print(f"    ✅ Sample query    : returned {len(items)} item(s)")
                for i, item in enumerate(items, 1):
                    print(f"       {i}) id: {item.get('id', 'N/A')}")
            else:
                print(f"\n[5] Query skipped — set CONTAINER_NAME to enable")
        else:
            print(f"\n[3] Database check skipped — set DATABASE_NAME to enable")
            print(f"\n[4] Container check skipped — set DATABASE_NAME to enable")
            print(f"\n[5] Query check skipped — set DATABASE_NAME to enable")

        print("\n" + "=" * 55)
        print("  ✅ ALL CHECKS PASSED — credentials valid!")
        print("=" * 55)
        return True

    except exceptions.CosmosHttpResponseError as e:
        if e.status_code == 401:
            print(f"\n  ❌ AUTHENTICATION FAILED")
            print(f"     Reason : Invalid Cosmos DB key in URI")
            print(f"     Fix    : Copy the correct URI from Azure Portal → Keys")
        elif e.status_code == 403:
            print(f"\n  ⚠️  CREDENTIALS VALID but access denied")
            print(f"     Fix    : Check firewall or RBAC roles in Azure Portal")
        elif e.status_code == 404:
            print(f"\n  ❌ RESOURCE NOT FOUND")
            print(f"     Fix    : Check DATABASE_NAME and CONTAINER_NAME")
        else:
            print(f"\n  ❌ COSMOS DB ERROR : HTTP {e.status_code}")
            print(f"     Message : {e.message}")
        return False

    except Exception as e:
        if "Name or service not known" in str(e) or "Failed to establish" in str(e):
            print(f"\n  ❌ CONNECTION FAILED")
            print(f"     Reason : Cannot reach Cosmos DB endpoint")
            print(f"     Fix    : Check your COSMOS_URI endpoint URL")
        else:
            print(f"\n  ❌ UNEXPECTED ERROR : {e}")
        return False


if __name__ == "__main__":
    check_cosmos_uri()
