#!/usr/bin/env python3


import re
import json
import csv
import sys
import time
import base64
import argparse
from datetime import datetime, timezone
from pathlib import Path

try:
    import requests
except ImportError:
    print("[ERROR] Missing dependency. Run:  pip install requests")
    sys.exit(1)


# ─────────────────────────────────────────────────────────────
# ★ CONFIG — set your values here directly
# ─────────────────────────────────────────────────────────────
# Paste your GitHub token below (ghp_xxxxxxxxxxxxxxxxxxxx)
# Get one at: https://github.com/settings/tokens
# Leave as "" to run without a token (60 req/hr limit)

GITHUB_TOKEN = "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"   # e.g. "ghp_abc123xyz..."


# ─────────────────────────────────────────────────────────────
# Detection patterns
# ─────────────────────────────────────────────────────────────

PATTERNS = [
    # ── Cloud provider keys ──────────────────────────────────
    dict(name="aws_access_key_id",      severity="CRITICAL", description="AWS Access Key ID",
         regex=r"(?<![A-Z0-9])(AKIA[0-9A-Z]{16})(?![A-Z0-9])"),
    dict(name="aws_secret_access_key",  severity="CRITICAL", description="AWS Secret Access Key",
         regex=r"(?i)aws[_\-\s]*(?:secret[_\-\s]*)?(?:access[_\-\s]*)?key[_\-\s]*[:=]\s*[\"']?([A-Za-z0-9\/+=]{40})[\"']?"),
    dict(name="google_api_key",         severity="HIGH",     description="Google API Key",
         regex=r"AIza[0-9A-Za-z\-_]{35}"),
    dict(name="google_oauth_client",    severity="HIGH",     description="Google OAuth Client ID",
         regex=r"[0-9]+-[0-9A-Za-z_]{32}\.apps\.googleusercontent\.com"),
    dict(name="azure_storage_conn",     severity="CRITICAL", description="Azure Storage connection string",
         regex=r"DefaultEndpointsProtocol=https;AccountName=[^;]+;AccountKey=[A-Za-z0-9+\/=]{88}"),
    dict(name="azure_sas_token",        severity="HIGH",     description="Azure SAS Token",
         regex=r"(?i)sv=\d{4}-\d{2}-\d{2}&s[a-z]=&[a-z0-9%=&]+sig=[A-Za-z0-9%+\/=]{40,}"),

    # ── GitHub tokens ────────────────────────────────────────
    dict(name="github_pat",             severity="CRITICAL", description="GitHub Personal Access Token",
         regex=r"ghp_[A-Za-z0-9]{36}"),
    dict(name="github_pat_v2",          severity="CRITICAL", description="GitHub Fine-Grained PAT",
         regex=r"github_pat_[A-Za-z0-9_]{82}"),
    dict(name="github_oauth",           severity="HIGH",     description="GitHub OAuth Token",
         regex=r"gho_[A-Za-z0-9]{36}"),
    dict(name="github_app_token",       severity="HIGH",     description="GitHub App Token",
         regex=r"ghs_[A-Za-z0-9]{36}"),

    # ── AI / ML platforms ────────────────────────────────────
    dict(name="openai_api_key",         severity="CRITICAL", description="OpenAI API Key",
         regex=r"sk-[A-Za-z0-9]{20,}T3BlbkFJ[A-Za-z0-9]{20,}|sk-proj-[A-Za-z0-9_\-]{50,}"),
    dict(name="anthropic_api_key",      severity="CRITICAL", description="Anthropic API Key",
         regex=r"sk-ant-[A-Za-z0-9\-_]{90,}"),
    dict(name="huggingface_token",      severity="HIGH",     description="HuggingFace Token",
         regex=r"hf_[A-Za-z0-9]{34,}"),

    # ── Payment & communication ──────────────────────────────
    dict(name="stripe_secret_key",      severity="CRITICAL", description="Stripe Live Secret Key",
         regex=r"sk_live_[0-9A-Za-z]{24,}"),
    dict(name="stripe_publishable_key", severity="MEDIUM",   description="Stripe Live Publishable Key",
         regex=r"pk_live_[0-9A-Za-z]{24,}"),
    dict(name="stripe_test_key",        severity="LOW",      description="Stripe Test Key",
         regex=r"sk_test_[0-9A-Za-z]{24,}"),
    dict(name="twilio_account_sid",     severity="HIGH",     description="Twilio Account SID",
         regex=r"AC[0-9a-fA-F]{32}"),
    dict(name="twilio_auth_token",      severity="HIGH",     description="Twilio Auth Token",
         regex=r"(?i)twilio.{0,20}[0-9a-fA-F]{32}"),
    dict(name="sendgrid_api_key",       severity="HIGH",     description="SendGrid API Key",
         regex=r"SG\.[A-Za-z0-9\-_]{22}\.[A-Za-z0-9\-_]{43}"),
    dict(name="mailgun_api_key",        severity="HIGH",     description="Mailgun API Key",
         regex=r"key-[0-9a-zA-Z]{32}"),
    dict(name="mailchimp_api_key",      severity="HIGH",     description="Mailchimp API Key",
         regex=r"[0-9a-f]{32}-us[0-9]{1,2}"),

    # ── Messaging & infra ────────────────────────────────────
    dict(name="slack_token",            severity="HIGH",     description="Slack Token",
         regex=r"xox[baprs]-[0-9A-Za-z\-]{10,48}"),
    dict(name="slack_webhook",          severity="HIGH",     description="Slack Webhook URL",
         regex=r"https://hooks\.slack\.com/services/T[A-Z0-9]{8,}/B[A-Z0-9]{8,}/[A-Za-z0-9]{24}"),
    dict(name="discord_webhook",        severity="MEDIUM",   description="Discord Webhook URL",
         regex=r"https://discord(?:app)?\.com/api/webhooks/[0-9]{17,19}/[A-Za-z0-9\-_]{60,}"),
    dict(name="firebase_server_key",    severity="HIGH",     description="Firebase Server Key",
         regex=r"AAAA[A-Za-z0-9_-]{7}:[A-Za-z0-9_-]{140}"),
    dict(name="heroku_api_key",         severity="HIGH",     description="Heroku API Key",
         regex=r"(?i)heroku.{0,20}[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"),
    dict(name="npm_token",              severity="HIGH",     description="NPM Access Token",
         regex=r"npm_[A-Za-z0-9]{36}"),
    dict(name="pypi_token",             severity="HIGH",     description="PyPI Upload Token",
         regex=r"pypi-AgEIcHlwaS5vcmc[A-Za-z0-9\-_]{50,}"),
    dict(name="digitalocean_pat",       severity="HIGH",     description="DigitalOcean Personal Access Token",
         regex=r"dop_v1_[A-Za-z0-9]{64}"),

    # ── Credentials in code ──────────────────────────────────
    dict(name="hardcoded_password",     severity="HIGH",     description="Hardcoded password",
         regex=r"(?i)(?:password|passwd|pwd)\s*[:=]\s*[\"']([^\"'\s]{4,})[\"']"),
    dict(name="generic_secret",         severity="HIGH",     description="Generic secret variable",
         regex=r"(?i)(?:secret|private_key|client_secret|api_secret|app_secret)\s*[:=]\s*[\"']([^\"'\s]{6,})[\"']"),
    dict(name="basic_auth_url",         severity="HIGH",     description="Basic auth credentials in URL",
         regex=r"https?://[^:\s/]{1,64}:[^@\s/]{4,64}@[a-zA-Z0-9.\-]+"),
    dict(name="db_connection_string",   severity="CRITICAL", description="Database connection string with credentials",
         regex=r"(?i)(?:mongodb(?:\+srv)?|mysql|postgresql|postgres|redis|mssql)://[^:\s]{1,64}:[^@\s]{4,64}@[^\s\"']{4,}"),
    dict(name="db_password_env",        severity="HIGH",     description="Database password in env var",
         regex=r"(?i)(?:DB_PASSWORD|DATABASE_PASSWORD|MYSQL_PASSWORD|POSTGRES_PASSWORD|REDIS_PASSWORD)\s*[:=]\s*[\"']?([^\"'{\s]{4,})[\"']?"),

    # ── Private keys & tokens ────────────────────────────────
    dict(name="private_key_block",      severity="CRITICAL", description="Private Key (RSA/EC/DSA/OpenSSH)",
         regex=r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
    dict(name="pgp_private_key",        severity="CRITICAL", description="PGP Private Key Block",
         regex=r"-----BEGIN PGP PRIVATE KEY BLOCK-----"),
    dict(name="jwt_token",              severity="MEDIUM",   description="JSON Web Token (JWT)",
         regex=r"eyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),

    # ── Info / recon ─────────────────────────────────────────
    dict(name="email_address",          severity="LOW",      description="Email address",
         regex=r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,7}\b"),
    dict(name="internal_ip_address",    severity="LOW",      description="Internal/private IP address",
         regex=r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b"),
    dict(name="bitcoin_address",        severity="LOW",      description="Bitcoin wallet address",
         regex=r"\b(?:[13][a-km-zA-HJ-NP-Z1-9]{25,34}|bc1[a-z0-9]{39,59})\b"),
    dict(name="ethereum_address",       severity="LOW",      description="Ethereum wallet address",
         regex=r"\b0x[a-fA-F0-9]{40}\b"),
]

# ─────────────────────────────────────────────────────────────
# File filtering
# ─────────────────────────────────────────────────────────────

SCAN_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rb", ".php",
    ".cs", ".cpp", ".c", ".h", ".rs", ".swift", ".kt", ".scala",
    ".env", ".yml", ".yaml", ".json", ".toml", ".ini", ".cfg", ".conf",
    ".xml", ".sh", ".bash", ".zsh", ".fish", ".ps1", ".bat", ".cmd",
    ".tf", ".tfvars", ".hcl", ".gradle", ".properties", ".plist",
    ".md", ".txt", ".html", ".htm", ".vue", ".svelte", ".dockerfile",
    ".htaccess", ".nginx", ".jenkinsfile",
}

SKIP_FILENAMES = {
    "package-lock.json", "yarn.lock", "poetry.lock", "Pipfile.lock",
    "composer.lock", "Gemfile.lock", "go.sum", "npm-shrinkwrap.json",
    "pnpm-lock.yaml", "bun.lockb",
}

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
SEVERITY_COLORS = {
    "CRITICAL": "\033[91m",  # bright red
    "HIGH":     "\033[93m",  # yellow
    "MEDIUM":   "\033[94m",  # blue
    "LOW":      "\033[96m",  # cyan
}
RESET = "\033[0m"
BOLD  = "\033[1m"
GREEN = "\033[92m"
DIM   = "\033[2m"


# ─────────────────────────────────────────────────────────────
# Scanner class
# ─────────────────────────────────────────────────────────────

class GitHubScanner:
    def __init__(self, repo: str, token: str = None, branch: str = ""):
        self.repo   = repo.strip("/").replace("https://github.com/", "").rstrip(".git")
        self.token  = token
        self.branch = branch
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/vnd.github.v3+json"})
        if token:
            self.session.headers["Authorization"] = f"token {token}"
        self.findings     = []  # type: list
        self.files_scanned  = 0
        self.files_skipped  = 0
        self.rate_remaining = None

    # ── HTTP ─────────────────────────────────────────────────

    def _get(self, url: str, params: dict = None):
        try:
            r = self.session.get(url, params=params, timeout=20)
            self.rate_remaining = r.headers.get("X-RateLimit-Remaining")
            if r.status_code == 401:
                self._die("Invalid token — check your GitHub PAT.")
            if r.status_code == 403:
                if self.rate_remaining == "0":
                    reset_ts = int(r.headers.get("X-RateLimit-Reset", 0))
                    wait = max(0, reset_ts - int(time.time()))
                    self._die(f"Rate limit reached. Resets in {wait//60}m {wait%60}s. Add --token for 5,000 req/hr.")
                self._die("GitHub API returned 403 — token may lack 'repo' scope.")
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            print(f"  {SEVERITY_COLORS['HIGH']}[!] Request error: {e}{RESET}")
            return None

    def _die(self, msg: str):
        print(f"\n{SEVERITY_COLORS['CRITICAL']}[FATAL] {msg}{RESET}\n")
        sys.exit(1)

    # ── Repo info ─────────────────────────────────────────────

    def get_repo_info(self) -> dict:
        data = self._get(f"https://api.github.com/repos/{self.repo}")
        if not data:
            self._die(f"Cannot access repo '{self.repo}'. Check name and token permissions.")
        self.branch = self.branch or data.get("default_branch", "main")
        return {
            "full_name":      data.get("full_name"),
            "description":    data.get("description"),
            "language":       data.get("language"),
            "stars":          data.get("stargazers_count"),
            "forks":          data.get("forks_count"),
            "private":        data.get("private"),
            "default_branch": data.get("default_branch"),
            "scanned_branch": self.branch,
            "url":            data.get("html_url"),
        }

    def get_file_tree(self):  # returns list of dicts
        url  = f"https://api.github.com/repos/{self.repo}/git/trees/{self.branch}?recursive=1"
        data = self._get(url)
        if not data or "tree" not in data:
            self._die(f"Could not fetch file tree for branch '{self.branch}'.")
        if data.get("truncated"):
            print(f"  {SEVERITY_COLORS['HIGH']}[WARN] Repo tree was truncated by GitHub (very large repo). Some files may be missed.{RESET}")
        return [f for f in data["tree"] if f.get("type") == "blob"]

    def get_file_content(self, path: str):  # returns Optional[str]
        url  = f"https://api.github.com/repos/{self.repo}/contents/{requests.utils.quote(path, safe='/')}?ref={self.branch}"
        data = self._get(url)
        if not data or isinstance(data, list):
            return None
        if data.get("encoding") == "base64" and data.get("content"):
            try:
                raw = base64.b64decode(data["content"].replace("\n", ""))
                return raw.decode("utf-8", errors="replace")
            except Exception:
                return None
        return data.get("content") if isinstance(data.get("content"), str) else None

    # ── File filtering ───────────────────────────────────────

    def should_scan(self, path: str) -> bool:
        name = Path(path).name
        if name.lower() in SKIP_FILENAMES:
            return False
        suffix = Path(path).suffix.lower()
        if not suffix:
            return name.lower() in {"dockerfile", "jenkinsfile", "makefile", ".env",
                                     ".bashrc", ".zshrc", ".profile", ".htaccess"}
        return suffix in SCAN_EXTENSIONS

    # ── Content scanning ─────────────────────────────────────

    def scan_content(self, content: str, file_path: str):  # returns list of dicts
        results = []
        for i, line in enumerate(content.splitlines(), 1):
            for pat in PATTERNS:
                if re.search(pat["regex"], line, re.IGNORECASE if "(?i)" not in pat["regex"] else 0):
                    results.append({
                        "pattern":     pat["name"],
                        "severity":    pat["severity"],
                        "description": pat["description"],
                        "file":        file_path,
                        "line_number": i,
                        "snippet":     line.strip(),
                        "file_url":    f"https://github.com/{self.repo}/blob/{self.branch}/{file_path}#L{i}",
                    })
        return results

    # ── Main scan loop ────────────────────────────────────────

    def run(self) -> dict:
        print(f"\n{BOLD}{'='*62}{RESET}")
        print(f"{BOLD}  GitHub Secret Scanner  v3{RESET}")
        print(f"{BOLD}{'='*62}{RESET}\n")

        repo_info = self.get_repo_info()
        print(f"  {BOLD}Repo  :{RESET} {repo_info['full_name']}")
        print(f"  {BOLD}Branch:{RESET} {self.branch}")
        print(f"  {BOLD}Lang  :{RESET} {repo_info['language'] or 'N/A'}   "
              f"{BOLD}Stars:{RESET} {repo_info['stars']}   "
              f"{BOLD}Private:{RESET} {repo_info['private']}")
        print()

        all_files    = self.get_file_tree()
        scan_targets = [f for f in all_files if self.should_scan(f["path"])]
        skipped      = len(all_files) - len(scan_targets)
        total        = len(scan_targets)
        print(f"  Found {len(all_files)} files — scanning {total} ({skipped} binary/lock files skipped)\n")

        for idx, file_info in enumerate(scan_targets, 1):
            path    = file_info["path"]
            bar_pct = int((idx / total) * 30)
            bar     = "█" * bar_pct + "░" * (30 - bar_pct)
            print(f"\r  [{bar}] {idx}/{total}  {DIM}{path[:55]:<55}{RESET}", end="", flush=True)

            content = self.get_file_content(path)
            if content is None:
                self.files_skipped += 1
                continue

            hits = self.scan_content(content, path)
            self.files_scanned += 1

            if hits:
                self.findings.extend(hits)
                sev_summary = {}
                for h in hits:
                    sev_summary[h["severity"]] = sev_summary.get(h["severity"], 0) + 1
                parts = "  ".join(
                    f"{SEVERITY_COLORS[s]}{c}×{s}{RESET}"
                    for s, c in sev_summary.items()
                )
                print(f"\r  {SEVERITY_COLORS['CRITICAL']}FOUND{RESET} {path[:50]:<50}  {parts}     ")

        print(f"\r  {'█'*30} Done!{' '*40}")
        print()

        self.findings.sort(key=lambda x: SEVERITY_ORDER.get(x["severity"], 9))
        return self._build_report(repo_info)

    # ── Report builder ────────────────────────────────────────

    def _build_report(self, repo_info: dict) -> dict:
        counts = {s: 0 for s in SEVERITY_ORDER}
        for f in self.findings:
            counts[f["severity"]] = counts.get(f["severity"], 0) + 1

        file_hits = {}  # type: dict
        for f in self.findings:
            file_hits[f["file"]] = file_hits.get(f["file"], 0) + 1
        top_files = sorted(file_hits.items(), key=lambda x: -x[1])[:10]

        return {
            "scan_metadata": {
                "tool":            "github-secret-scanner",
                "version":         "3.0",
                "scanned_at":      datetime.now(timezone.utc).isoformat(),
                "repository":      self.repo,
                "branch":          self.branch,
                "files_scanned":   self.files_scanned,
                "files_skipped":   self.files_skipped,
                "total_findings":  len(self.findings),
            },
            "repository_info": repo_info,
            "summary": {
                "severity_counts":   counts,
                "patterns_triggered": sorted({f["pattern"] for f in self.findings}),
                "top_affected_files": [{"file": f, "count": c} for f, c in top_files],
            },
            "findings": self.findings,
        }


# ─────────────────────────────────────────────────────────────
# Output writers
# ─────────────────────────────────────────────────────────────

def write_json(report: dict, path: str):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"  {GREEN}[JSON]{RESET} Saved → {path}")


def write_csv(report: dict, path: str):
    findings = report["findings"]
    meta     = report["scan_metadata"]
    repo     = report["repository_info"]

    fieldnames = [
        "severity", "description", "pattern",
        "file", "line_number", "snippet", "file_url",
        "repository", "branch", "scanned_at",
    ]

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()

        if not findings:
            empty_row = {k: "" for k in fieldnames}
            empty_row.update({
                "description": "No findings",
                "repository":  meta["repository"],
                "branch":      meta["branch"],
                "scanned_at":  meta["scanned_at"],
            })
            writer.writerow(empty_row)
        else:
            for finding in findings:
                writer.writerow({
                    **finding,
                    "repository": meta["repository"],
                    "branch":     meta["branch"],
                    "scanned_at": meta["scanned_at"],
                })

    print(f"  {GREEN}[CSV] {RESET} Saved → {path}")


def write_summary_csv(report: dict, path: str):
    """Write a separate summary CSV with per-file counts."""
    meta  = report["scan_metadata"]
    rows  = report["summary"]["top_affected_files"]
    counts = report["summary"]["severity_counts"]

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["GitHub Secret Scanner — Summary Report"])
        writer.writerow(["Repository", meta["repository"]])
        writer.writerow(["Branch", meta["branch"]])
        writer.writerow(["Scanned at", meta["scanned_at"]])
        writer.writerow(["Files scanned", meta["files_scanned"]])
        writer.writerow(["Total findings", meta["total_findings"]])
        writer.writerow([])
        writer.writerow(["Severity", "Count"])
        for sev, cnt in counts.items():
            writer.writerow([sev, cnt])
        writer.writerow([])
        writer.writerow(["Top Affected Files", "Findings"])
        for row in rows:
            writer.writerow([row["file"], row["count"]])

    print(f"  {GREEN}[CSV] {RESET} Summary → {path}")


# ─────────────────────────────────────────────────────────────
# Print console summary
# ─────────────────────────────────────────────────────────────

def print_summary(report: dict):
    meta   = report["scan_metadata"]
    counts = report["summary"]["severity_counts"]
    total  = meta["total_findings"]

    print(f"\n{BOLD}{'='*62}{RESET}")
    print(f"{BOLD}  Scan Summary{RESET}")
    print(f"{'─'*62}")
    print(f"  Files scanned : {meta['files_scanned']}")
    print(f"  Total findings: {BOLD}{total}{RESET}")
    print()
    for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
        cnt = counts[sev]
        bar = "■" * min(cnt, 30)
        col = SEVERITY_COLORS[sev]
        print(f"  {col}{sev:<10}{RESET}  {cnt:>4}  {col}{bar}{RESET}")

    if report["summary"]["top_affected_files"]:
        print(f"\n  {'Top affected files':}")
        for item in report["summary"]["top_affected_files"][:5]:
            print(f"    {DIM}{item['file']}{RESET}  ({item['count']} findings)")
    print(f"{BOLD}{'='*62}{RESET}\n")


# ─────────────────────────────────────────────────────────────
# CLI entry point
# ─────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Scan a GitHub repository for secrets, API keys, passwords, emails, and more.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Output formats:
  json   — single JSON file (default)
  csv    — two CSV files: one with all findings, one with summary
  both   — all three files

Examples:
  python github_scanner.py torvalds/linux
  python github_scanner.py owner/repo --token ghp_xxxx --format csv
  python github_scanner.py owner/repo --token ghp_xxxx --format both --output scan
  python github_scanner.py https://github.com/owner/repo --format json
        """,
    )
    parser.add_argument("repo",
        help="GitHub repo as 'owner/repo' or full GitHub URL")
    parser.add_argument("--token", "-t", default=None,
        help="GitHub Personal Access Token (recommended)")
    parser.add_argument("--branch", "-b", default="",
        help="Branch to scan (default: repo's default branch)")
    parser.add_argument("--format", "-f", default=None,
        choices=["json", "csv", "both"],
        help="Output format: json | csv | both")
    parser.add_argument("--output", "-o", default=None,
        help="Output file base name (without extension). Default: <owner>_<repo>_scan")
    args = parser.parse_args()

    # ── Ask for format if not provided ───────────────────────
    fmt = args.format
    if not fmt:
        print("\n  Choose output format:")
        print("    1  JSON  — structured data, easy to parse")
        print("    2  CSV   — opens in Excel / Google Sheets")
        print("    3  Both  — JSON + CSV\n")
        while True:
            choice = input("  Enter 1, 2 or 3: ").strip()
            if choice == "1": fmt = "json";  break
            if choice == "2": fmt = "csv";   break
            if choice == "3": fmt = "both";  break
            print("  Please enter 1, 2 or 3.")

    # ── Resolve token: CLI flag > hardcoded config ────────────
    token = args.token or GITHUB_TOKEN or None
    if token:
        print(f"  Using GitHub token: {token[:8]}{'*' * (len(token)-10)}{token[-2:]}")
    else:
        print("  No token set — limited to 60 API requests/hr (small repos only)")

    # ── Base output name ─────────────────────────────────────
    safe_repo = args.repo.replace("https://github.com/", "").strip("/").replace("/", "_")
    base_name = args.output or f"{safe_repo}_scan"

    # ── Run scan ─────────────────────────────────────────────
    scanner = GitHubScanner(repo=args.repo, token=token, branch=args.branch)
    report  = scanner.run()

    # ── Save output ──────────────────────────────────────────
    print(f"\n  Saving report(s)...\n")

    if fmt in ("json", "both"):
        write_json(report, f"{base_name}.json")

    if fmt in ("csv", "both"):
        write_csv(report,         f"{base_name}_findings.csv")
        write_summary_csv(report, f"{base_name}_summary.csv")

    print_summary(report)


if __name__ == "__main__":
    main()
