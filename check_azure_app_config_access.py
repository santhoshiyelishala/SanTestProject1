#!/usr/bin/env python3
#pip install azure-appconfiguration azure-identity

import sys
import time

# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------

# METHOD 1: Connection String (simplest — no Tenant/Client ID needed)
CONNECTION_STRING = "Endpoint=https://<your-store>.azconfig.io;Id=<key-id>;Secret=<secret>"

# METHOD 2: Service Principal
ENDPOINT      = "https://<your-store>.azconfig.io"
TENANT_ID     = "<your-tenant-id>"
CLIENT_ID     = "<your-client-id>"
CLIENT_SECRET = "<your-client-secret>"

# METHOD 3: Managed Identity (Azure VM / App Service only)
# Just set ENDPOINT above

# Choose: "connection_string" | "service_principal" | "managed_identity"
AUTH_METHOD = "connection_string"

# Optional filters
KEY_FILTER   = "*"    # e.g. "MyApp:*" to filter by prefix, "*" for all
LABEL_FILTER = "*"    # e.g. "production" or "*" for all labels

# ---------------------------------------------------------------------------


def print_header(method: str, endpoint: str):
    print("=" * 60)
    print("   Azure App Configuration – Access Checker")
    print("=" * 60)
    print(f"\n🔧  Auth method : {method}")
    print(f"    Endpoint    : {endpoint}")
    print(f"    Key filter  : {KEY_FILTER}")
    print(f"    Label filter: {LABEL_FILTER}")
    print("-" * 60)


def check_packages(method: str):
    missing = []
    try:
        import azure.appconfiguration
    except ImportError:
        missing.append("azure-appconfiguration")
    if method in ("service_principal", "managed_identity"):
        try:
            import azure.identity
        except ImportError:
            missing.append("azure-identity")
    if missing:
        print("❌  Missing packages. Install with:")
        print(f"    pip install {' '.join(missing)}")
        sys.exit(1)


def display_settings(settings: list):
    if not settings:
        print("    ⚠️  No keys found matching the filter.")
        return

    print(f"\n{'KEY':<35} {'LABEL':<15} {'VALUE':<30}")
    print("-" * 80)
    for s in settings:
        key   = (s.key   or "")[:34]
        label = (s.label or "(no label)")[:14]
        value = str(s.value or "")[:29] if s.value else "(empty)"
        # Mask anything that looks like a secret
        if any(x in s.key.lower() for x in ["secret", "password", "key", "token", "pwd"]):
            value = "*" * min(len(value), 10) + "  [masked]"
        print(f"    {key:<35} {label:<15} {value:<30}")


def run_check(client, method: str, endpoint: str):
    from azure.core.exceptions import HttpResponseError, ClientAuthenticationError

    print_header(method, endpoint)

    try:
        start    = time.time()
        settings = list(client.list_configuration_settings(
            key_filter=KEY_FILTER,
            label_filter=LABEL_FILTER,
        ))
        elapsed  = round((time.time() - start) * 1000, 1)

        print(f"\n✅  CONNECTION SUCCESSFUL")
        print(f"    Round-trip  : {elapsed} ms")
        print(f"    Total keys  : {len(settings)}")

        display_settings(settings)

        # Breakdown by label
        labels = {}
        for s in settings:
            lbl = s.label or "(no label)"
            labels[lbl] = labels.get(lbl, 0) + 1
        if labels:
            print(f"\n📊  Keys by label:")
            for lbl, count in sorted(labels.items(), key=lambda x: -x[1]):
                print(f"    {lbl:<25} {count} key(s)")

        return True

    except ClientAuthenticationError as e:
        print(f"\n❌  AUTHENTICATION FAILED")
        print(f"    {e.message}")
        if method == "connection_string":
            print("    • Verify the full connection string (Id + Secret)")
        elif method == "service_principal":
            print("    • Verify Tenant ID, Client ID, and Client Secret")
            print("    • Ensure the SP has 'App Configuration Data Reader' role")
        elif method == "managed_identity":
            print("    • Ensure Managed Identity is enabled on this resource")
            print("    • Ensure it has 'App Configuration Data Reader' role")

    except HttpResponseError as e:
        print(f"\n❌  HTTP ERROR {e.status_code}: {e.reason}")
        if e.status_code == 403:
            print("    • Credentials are valid but lack read permission")
            print("    • Assign 'App Configuration Data Reader' role in IAM")
        elif e.status_code == 404:
            print("    • Store endpoint not found – check ENDPOINT/CONNECTION_STRING")

    except Exception as e:
        print(f"\n❌  UNEXPECTED ERROR: {type(e).__name__}: {e}")

    return False


def main():
    method = AUTH_METHOD

    check_packages(method)

    from azure.appconfiguration import AzureAppConfigurationClient

    if method == "connection_string":
        # Extract endpoint from connection string for display
        endpoint = next(
            (p.split("=", 1)[1] for p in CONNECTION_STRING.split(";") if p.startswith("Endpoint=")),
            CONNECTION_STRING[:40] + "..."
        )
        client = AzureAppConfigurationClient.from_connection_string(CONNECTION_STRING)
        run_check(client, "Connection String", endpoint)

    elif method == "service_principal":
        from azure.identity import ClientSecretCredential
        credential = ClientSecretCredential(
            tenant_id=TENANT_ID,
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET,
        )
        client = AzureAppConfigurationClient(base_url=ENDPOINT, credential=credential)
        run_check(client, "Service Principal", ENDPOINT)

    elif method == "managed_identity":
        from azure.identity import ManagedIdentityCredential
        credential = ManagedIdentityCredential()
        client = AzureAppConfigurationClient(base_url=ENDPOINT, credential=credential)
        run_check(client, "Managed Identity", ENDPOINT)

    else:
        print(f"❌  Unknown AUTH_METHOD: '{method}'")
        print("    Choose: connection_string | service_principal | managed_identity")
        sys.exit(1)

    print()


if __name__ == "__main__":
    main()
