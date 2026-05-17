#!/usr/bin/env python3
"""
Azure API Management (APIM) Subscription Key Checker
Tests whether your APIM subscription key is valid and working.
"""

import sys
import time
import urllib.request
import urllib.error
import json

# ---------------------------------------------------------------------------
# CONFIGURATION – fill in your details
# ---------------------------------------------------------------------------

# Your APIM Gateway URL (base URL of your API)
APIM_BASE_URL = "https://<your-apim-name>.azure-api.net"

# Your Subscription Key (from APIM portal → Subscriptions)
SUBSCRIPTION_KEY = "<your-subscription-key>"

# How the key is passed – "header" (most common) or "query"
KEY_MODE = "header"

# Header name (default is Ocp-Apim-Subscription-Key, change if customized)
KEY_HEADER = "Ocp-Apim-Subscription-Key"

# Optional: a specific API path to test (e.g. "/myapi/v1/health")
# Leave as "/" to just ping the gateway root
TEST_PATH = "/"

# Optional: extra headers (e.g. Authorization, Content-Type)
EXTRA_HEADERS = {
    # "Authorization": "Bearer <token>",
}

# ---------------------------------------------------------------------------


def build_url(base: str, path: str, key: str, mode: str) -> str:
    base = base.rstrip("/")
    path = "/" + path.lstrip("/")
    url  = base + path
    if mode == "query":
        sep = "&" if "?" in url else "?"
        url += f"{sep}subscription-key={key}"
    return url


def check_apim(base_url: str, subscription_key: str, key_mode: str,
               key_header: str, test_path: str, extra_headers: dict):

    print("=" * 58)
    print("   Azure API Management – Subscription Key Checker")
    print("=" * 58)
    print(f"\n🔑  Gateway    : {base_url}")
    print(f"    Test path  : {test_path}")
    print(f"    Key mode   : {key_mode}")
    print(f"    Key (masked): {'*' * (len(subscription_key) - 4)}{subscription_key[-4:]}\n")
    print("-" * 58)

    url = build_url(base_url, test_path, subscription_key, key_mode)

    headers = {**extra_headers}
    if key_mode == "header":
        headers[key_header] = subscription_key

    req = urllib.request.Request(url, headers=headers, method="GET")

    try:
        start = time.time()
        with urllib.request.urlopen(req, timeout=10) as response:
            elapsed  = round((time.time() - start) * 1000, 1)
            status   = response.status
            reason   = response.reason
            raw_body = response.read(500)

            try:
                body = json.loads(raw_body)
                body_str = json.dumps(body, indent=2)[:300]
            except Exception:
                body_str = raw_body.decode("utf-8", errors="replace")[:300]

            print(f"✅  CONNECTION SUCCESSFUL")
            print(f"    Status     : {status} {reason}")
            print(f"    Round-trip : {elapsed} ms")
            if body_str.strip():
                print(f"    Response   :\n{body_str}")
            return True

    except urllib.error.HTTPError as e:
        elapsed = round((time.time() - start) * 1000, 1)
        body    = e.read(300).decode("utf-8", errors="replace")

        if e.code == 401:
            print("❌  UNAUTHORIZED (401)")
            print("    • Subscription key is invalid or missing")
            print("    • Check the key in APIM Portal → Subscriptions")

        elif e.code == 403:
            print("❌  FORBIDDEN (403)")
            print("    • Key is valid but lacks access to this API/product")
            print("    • Check the subscription is linked to the correct Product")

        elif e.code == 404:
            print("⚠️   NOT FOUND (404)")
            print("    • Key may be valid but TEST_PATH doesn't exist")
            print(f"    • Try a different TEST_PATH (current: '{test_path}')")

        elif e.code == 429:
            print("⚠️   RATE LIMITED (429)")
            print("    • Key is VALID but you've hit the rate limit")

        else:
            print(f"❌  HTTP ERROR {e.code}: {e.reason}")

        if body.strip():
            print(f"    Details    : {body[:200]}")

    except urllib.error.URLError as e:
        print("❌  CONNECTION FAILED")
        print(f"    {e.reason}")
        print("    • Check that APIM_BASE_URL is correct")
        print("    • Check your network / firewall")

    except Exception as e:
        print(f"❌  UNEXPECTED ERROR: {type(e).__name__}: {e}")

    return False


if __name__ == "__main__":
    # Allow overriding key from command line:
    # python check_apim.py <subscription-key> [base-url] [test-path]
    if len(sys.argv) >= 2:
        SUBSCRIPTION_KEY = sys.argv[1]
    if len(sys.argv) >= 3:
        APIM_BASE_URL = sys.argv[2]
    if len(sys.argv) >= 4:
        TEST_PATH = sys.argv[3]

    success = check_apim(
        base_url=APIM_BASE_URL,
        subscription_key=SUBSCRIPTION_KEY,
        key_mode=KEY_MODE,
        key_header=KEY_HEADER,
        test_path=TEST_PATH,
        extra_headers=EXTRA_HEADERS,
    )

    print()
    sys.exit(0 if success else 1)
