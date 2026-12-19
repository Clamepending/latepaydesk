#!/usr/bin/env bash
# Full CLI walkthrough on the fictional sample data, in a throwaway data folder.
# Shows the three demo cases: a slipped promise, a part payment, and a dispute.
set -euo pipefail
cd "$(dirname "$0")/.."
export LATEPAYDESK_HOME="$(mktemp -d)"
export LATEPAYDESK_TODAY="${LATEPAYDESK_TODAY:-2026-12-18}"
dd() { echo; printf "$ latepaydesk"; printf " %q" "$@"; echo; uv run --quiet latepaydesk "$@"; }

dd import sample/invoices.csv
dd aging
# History that happened before today (backdated with --date):
dd log INV-1003 --sent friendly --date 2026-11-20
dd log INV-1003 --promise 2026-12-10 --note "Client said: paying on the 10th" --date 2026-11-25
dd log INV-1010 --sent friendly --date 2026-10-15
dd log INV-1010 --sent firm --date 2026-11-01
dd pay INV-1002 1000 --date 2026-12-14 --note "bank transfer, rest next month"
dd dispute INV-1004 --note "Says the second batch of renders was out of scope"
# Today:
dd next
dd draft INV-1003 --sign "Sam Freelancer"
dd draft INV-1002 --sign "Sam Freelancer"
dd draft INV-1004 || true
dd log INV-1003 --sent final --note "Sent from Gmail"
dd log INV-1005 --promise 2026-12-23 --note "Phone call: paying before Christmas"
dd history INV-1003
dd digest
dd usage
rm -rf "$LATEPAYDESK_HOME"
