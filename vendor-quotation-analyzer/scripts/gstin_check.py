#!/usr/bin/env python3
"""
Deterministic GSTIN validator — the 'oracle' for vendor vetting.

A GSTIN is 15 chars: [2 state code][10 PAN][1 entity no][1 'Z'][1 checksum].
The 15th char is a checksum over the first 14. This verifies it with zero guessing,
so a mismatch is a HARD signal (the quote's GSTIN is fabricated or mistyped), not a hunch.

Usage:
    python gstin_check.py 27AAPFU0939F1ZV
    python gstin_check.py 27AAPFU0939F1ZV 29AAGCB7383J1Z4   # many at once
    python gstin_check.py --selftest

Output is JSON per GSTIN so the calling agent can parse it.
Offline, stdlib only.
"""
import json
import re
import sys

CODEPOINTS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MOD = len(CODEPOINTS)  # 36

# State code -> state/UT name (as per GST). 97 = Other Territory, 99 = Centre Jurisdiction.
STATE_CODES = {
    "01": "Jammu & Kashmir", "02": "Himachal Pradesh", "03": "Punjab",
    "04": "Chandigarh", "05": "Uttarakhand", "06": "Haryana", "07": "Delhi",
    "08": "Rajasthan", "09": "Uttar Pradesh", "10": "Bihar", "11": "Sikkim",
    "12": "Arunachal Pradesh", "13": "Nagaland", "14": "Manipur", "15": "Mizoram",
    "16": "Tripura", "17": "Meghalaya", "18": "Assam", "19": "West Bengal",
    "20": "Jharkhand", "21": "Odisha", "22": "Chhattisgarh", "23": "Madhya Pradesh",
    "24": "Gujarat", "25": "Daman & Diu", "26": "Dadra & Nagar Haveli",
    "27": "Maharashtra", "28": "Andhra Pradesh (old)", "29": "Karnataka",
    "30": "Goa", "31": "Lakshadweep", "32": "Kerala", "33": "Tamil Nadu",
    "34": "Puducherry", "35": "Andaman & Nicobar", "36": "Telangana",
    "37": "Andhra Pradesh", "38": "Ladakh", "97": "Other Territory",
    "99": "Centre Jurisdiction",
}

GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][0-9A-Z]Z[0-9A-Z]$")


def checksum(first14: str) -> str:
    """Compute the expected 15th checksum char from the first 14 chars."""
    factor = 2
    total = 0
    for ch in reversed(first14):
        cp = CODEPOINTS.index(ch)
        addend = factor * cp
        factor = 1 if factor == 2 else 2
        addend = (addend // MOD) + (addend % MOD)
        total += addend
    return CODEPOINTS[(MOD - (total % MOD)) % MOD]


def check(gstin: str) -> dict:
    g = (gstin or "").strip().upper().replace(" ", "")
    out = {"gstin": g, "valid": False, "reasons": []}
    if len(g) != 15:
        out["reasons"].append(f"length is {len(g)}, must be 15")
        return out
    if not GSTIN_RE.match(g):
        out["reasons"].append("format does not match the GSTIN pattern (2 digits + PAN + entity + Z + check)")
        # keep going so we still report state/checksum where possible
    state = g[:2]
    out["state_code"] = state
    out["state"] = STATE_CODES.get(state, "UNKNOWN state code")
    if state not in STATE_CODES:
        out["reasons"].append(f"state code {state} is not a valid GST state code")
    out["pan"] = g[2:12]
    out["entity_number"] = g[12]
    expected = checksum(g[:14])
    out["checksum_expected"] = expected
    out["checksum_actual"] = g[14]
    if expected != g[14]:
        out["reasons"].append(f"checksum mismatch: expected '{expected}', got '{g[14]}' - GSTIN is fabricated or mistyped")
    out["valid"] = not out["reasons"]
    return out


def selftest() -> int:
    known_valid = ["27AAPFU0939F1ZV", "29AAGCB7383J1Z4", "24AAACC1206D1ZM"]
    ok = True
    for g in known_valid:
        r = check(g)
        status = "PASS" if r["valid"] else "FAIL"
        if not r["valid"]:
            ok = False
        print(f"[{status}] {g} -> {r['state']} | check exp {r['checksum_expected']} act {r['checksum_actual']}")
    # a deliberately broken one (last char wrong)
    bad = "27AAPFU0939F1ZX"
    r = check(bad)
    print(f"[{'PASS' if not r['valid'] else 'FAIL'}] {bad} correctly flagged invalid ({r['reasons']})")
    if r["valid"]:
        ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    if args[0] == "--selftest":
        sys.exit(selftest())
    results = [check(a) for a in args]
    print(json.dumps(results if len(results) > 1 else results[0], indent=2))
