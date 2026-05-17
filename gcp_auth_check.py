"pip3 install google-auth google-cloud-storage google-cloud-resource-manager google-api-python-client"

import google.auth
from google.oauth2 import service_account
from google.cloud import storage, resourcemanager_v3
from google.auth.exceptions import DefaultCredentialsError, TransportError
import googleapiclient.discovery

# ── put your GCP credentials here ────────────────
SERVICE_ACCOUNT_FILE = "path/to/your/service_account.json"
PROJECT_ID           = "your_project_id"
# ─────────────────────────────────────────────────

SCOPES = [
    "https://www.googleapis.com/auth/cloud-platform",
    "https://www.googleapis.com/auth/cloudplatformprojects.readonly"
]

def check_gcp_credentials():
    print("=" * 55)
    print("          GCP Credential Checker")
    print("=" * 55)
    print(f"  Service Account : {SERVICE_ACCOUNT_FILE}")
    print(f"  Project ID      : {PROJECT_ID}")
    print("=" * 55)

    try:
        # Step 1 — Load credentials
        print("\n[1] Loading service account credentials...")
        credentials = service_account.Credentials.from_service_account_file(
            SERVICE_ACCOUNT_FILE,
            scopes=SCOPES
        )
        print(f"    ✅ Credentials loaded")
        print(f"    ✅ Service Account : {credentials.service_account_email}")

        # Step 2 — Verify identity via IAM
        print("\n[2] Verifying identity...")
        service = googleapiclient.discovery.build(
            "iam", "v1", credentials=credentials
        )
        sa_name = f"projects/{PROJECT_ID}/serviceAccounts/{credentials.service_account_email}"
        sa_info = service.projects().serviceAccounts().get(name=sa_name).execute()
        print(f"    ✅ Display Name   : {sa_info.get('displayName', 'N/A')}")
        print(f"    ✅ Email          : {sa_info.get('email')}")
        print(f"    ✅ Project        : {sa_info.get('projectId')}")
        print(f"    ✅ Disabled       : {sa_info.get('disabled', False)}")

        # Step 3 — Check project info
        print("\n[3] Fetching project info...")
        rm_service = googleapiclient.discovery.build(
            "cloudresourcemanager", "v1", credentials=credentials
        )
        project = rm_service.projects().get(projectId=PROJECT_ID).execute()
        print(f"    ✅ Project Name   : {project.get('name')}")
        print(f"    ✅ Project ID     : {project.get('projectId')}")
        print(f"    ✅ Project Number : {project.get('projectNumber')}")
        print(f"    ✅ Lifecycle      : {project.get('lifecycleState')}")

        # Step 4 — Test Cloud Storage access
        print("\n[4] Testing Cloud Storage access...")
        try:
            storage_client = storage.Client(
                project=PROJECT_ID,
                credentials=credentials
            )
            buckets = list(storage_client.list_buckets())
            if buckets:
                print(f"    ✅ Buckets found  : {len(buckets)}")
                for b in buckets[:5]:
                    print(f"       - {b.name} ({b.location})")
                if len(buckets) > 5:
                    print(f"       ... and {len(buckets) - 5} more")
            else:
                print(f"    ✅ Storage access works — no buckets found")
        except Exception as e:
            print(f"    ℹ️  Storage not accessible: {e}")

        # Step 5 — Test Compute Engine access
        print("\n[5] Testing Compute Engine access...")
        try:
            compute_service = googleapiclient.discovery.build(
                "compute", "v1", credentials=credentials
            )
            result = compute_service.instances().aggregatedList(
                project=PROJECT_ID
            ).execute()
            instances = []
            for zone, data in result.get("items", {}).items():
                if "instances" in data:
                    instances.extend(data["instances"])
            print(f"    ✅ VM Instances   : {len(instances)} found")
            for i in instances[:3]:
                print(f"       - {i['name']} ({i['status']})")
        except Exception as e:
            print(f"    ℹ️  Compute not accessible: {e}")

        print("\n" + "=" * 55)
        print("  ✅ ALL CHECKS PASSED — credentials valid!")
        print("=" * 55)
        return True

    except FileNotFoundError:
        print(f"\n  ❌ SERVICE ACCOUNT FILE NOT FOUND")
        print(f"     Fix : Check the path to your service account JSON file")
        print(f"           Current path: {SERVICE_ACCOUNT_FILE}")
        return False

    except DefaultCredentialsError as e:
        print(f"\n  ❌ INVALID CREDENTIALS")
        print(f"     Reason : {e}")
        print(f"     Fix    : Check your service account JSON file")
        return False

    except googleapiclient.errors.HttpError as e:
        code = e.resp.status
        if code == 401:
            print(f"\n  ❌ AUTHENTICATION FAILED")
            print(f"     Reason : Invalid or expired credentials")
            print(f"     Fix    : Regenerate your service account key")
        elif code == 403:
            print(f"\n  ⚠️  CREDENTIALS VALID but limited permissions")
            print(f"     Reason : Missing required IAM roles")
            print(f"     Fix    : Assign required roles in GCP Console")
        elif code == 404:
            print(f"\n  ❌ PROJECT NOT FOUND")
            print(f"     Fix    : Check your PROJECT_ID")
        else:
            print(f"\n  ❌ GCP ERROR : HTTP {code}")
            print(f"     Message : {e}")
        return False

    except Exception as e:
        print(f"\n  ❌ UNEXPECTED ERROR : {e}")
        return False


if __name__ == "__main__":
    check_gcp_credentials()
