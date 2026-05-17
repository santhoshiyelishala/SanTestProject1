"pip3 install azure-identity azure-mgmt-resource azure-mgmt-storage"

from azure.identity import ClientSecretCredential
from azure.mgmt.resource import ResourceManagementClient, SubscriptionClient
from azure.mgmt.storage import StorageManagementClient
from azure.core.exceptions import ClientAuthenticationError, HttpResponseError

# ── put your Azure credentials here ──────────────
TENANT_ID       = "your_tenant_id"
CLIENT_ID       = "your_client_id"
CLIENT_SECRET   = "your_client_secret"
SUBSCRIPTION_ID = "your_subscription_id"
# ─────────────────────────────────────────────────

def check_azure_credentials():
    print("=" * 55)
    print("          Azure Credential Checker")
    print("=" * 55)
    print(f"  Tenant ID       : {TENANT_ID[:8]}{'*' * (len(TENANT_ID) - 8)}")
    print(f"  Client ID       : {CLIENT_ID[:8]}{'*' * (len(CLIENT_ID) - 8)}")
    print(f"  Subscription ID : {SUBSCRIPTION_ID[:8]}{'*' * (len(SUBSCRIPTION_ID) - 8)}")
    print("=" * 55)

    try:
        # Step 1 — Authenticate
        print("\n[1] Authenticating with Azure...")
        credential = ClientSecretCredential(
            tenant_id=TENANT_ID,
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET
        )
        print(f"    ✅ Credential object created")

        # Step 2 — Verify subscription
        print("\n[2] Verifying subscription...")
        sub_client = SubscriptionClient(credential)
        subscription = sub_client.subscriptions.get(SUBSCRIPTION_ID)
        print(f"    ✅ Subscription Name  : {subscription.display_name}")
        print(f"    ✅ Subscription ID    : {subscription.subscription_id}")
        print(f"    ✅ State              : {subscription.state}")
        print(f"    ✅ Tenant ID          : {subscription.tenant_id}")

        # Step 3 — List resource groups
        print("\n[3] Listing Resource Groups...")
        resource_client = ResourceManagementClient(credential, SUBSCRIPTION_ID)
        groups = list(resource_client.resource_groups.list())
        if groups:
            print(f"    ✅ Resource Groups : {len(groups)} found")
            for g in groups[:5]:   # show first 5
                print(f"       - {g.name} ({g.location})")
            if len(groups) > 5:
                print(f"       ... and {len(groups) - 5} more")
        else:
            print(f"    ✅ Access works — no resource groups found")

        # Step 4 — List resources
        print("\n[4] Listing Azure Resources...")
        try:
            resources = list(resource_client.resources.list())
            print(f"    ✅ Total Resources : {len(resources)} found")
            # Group by type
            resource_types = {}
            for r in resources:
                rtype = r.type.split("/")[-1]
                resource_types[rtype] = resource_types.get(rtype, 0) + 1
            for rtype, count in list(resource_types.items())[:5]:
                print(f"       - {rtype}: {count}")
        except HttpResponseError as e:
            print(f"    ℹ️  Resource listing not accessible: {e.error.code}")

        # Step 5 — List storage accounts
        print("\n[5] Testing Storage access...")
        try:
            storage_client = StorageManagementClient(credential, SUBSCRIPTION_ID)
            accounts = list(storage_client.storage_accounts.list())
            if accounts:
                print(f"    ✅ Storage Accounts : {len(accounts)} found")
                for a in accounts[:3]:
                    print(f"       - {a.name} ({a.location})")
            else:
                print(f"    ✅ Storage access works — no accounts found")
        except HttpResponseError as e:
            print(f"    ℹ️  Storage not accessible: {e.error.code}")

        print("\n" + "=" * 55)
        print("  ✅ ALL CHECKS PASSED — credentials valid!")
        print("=" * 55)
        return True

    except ClientAuthenticationError as e:
        print(f"\n  ❌ AUTHENTICATION FAILED")
        print(f"     Reason : {e.message}")
        print(f"     Fix    : Check TENANT_ID, CLIENT_ID and CLIENT_SECRET")
        return False

    except HttpResponseError as e:
        code = e.error.code if e.error else "Unknown"
        if code == "SubscriptionNotFound":
            print(f"\n  ❌ SUBSCRIPTION NOT FOUND")
            print(f"     Fix : Check your SUBSCRIPTION_ID")
        elif code == "AuthorizationFailed":
            print(f"\n  ⚠️  CREDENTIALS VALID but limited permissions")
            print(f"     Reason : {e.message}")
        else:
            print(f"\n  ❌ AZURE ERROR : {code}")
            print(f"     Message : {e.message}")
        return False

    except Exception as e:
        print(f"\n  ❌ UNEXPECTED ERROR : {e}")
        return False


if __name__ == "__main__":
    check_azure_credentials()
