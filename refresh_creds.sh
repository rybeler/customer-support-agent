#!/usr/bin/env bash
# Rewrites creds.sh from whatever Vocareum credential block is on the clipboard.
# Vocareum rotates lab credentials every few hours and ships them in a different
# shape than creds.sh needs, so parse rather than hand-edit.
set -euo pipefail

cd "$(dirname "$0")"

pbpaste | python3 -c '
import re, sys, os, stat

text = sys.stdin.read()
wanted = ("aws_access_key_id", "aws_secret_access_key", "aws_session_token")
found = {}
for line in text.splitlines():
    line = line.strip().lstrip("export ").strip()
    if "=" not in line:
        continue
    key, _, value = line.partition("=")
    key = key.strip().lower()
    if key in wanted:
        found[key] = value.strip().strip("\"\x27")

missing = [k for k in wanted if not found.get(k)]
if missing:
    sys.exit("No encontre en el clipboard: " + ", ".join(missing))

path = "creds.sh"
with open(path, "w") as handle:
    handle.write(
        "# Load with `source creds.sh` - running it as ./creds.sh exports into a child\n"
        f"export AWS_ACCESS_KEY_ID={found[\"aws_access_key_id\"]}\n"
        f"export AWS_SECRET_ACCESS_KEY={found[\"aws_secret_access_key\"]}\n"
        f"export AWS_SESSION_TOKEN={found[\"aws_session_token\"]}\n"
        "export AWS_DEFAULT_REGION=us-east-1\n"
    )
os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
print(f"creds.sh reescrito: access key {found[\"aws_access_key_id\"][:8]}..., token {len(found[\"aws_session_token\"])} chars")
'
