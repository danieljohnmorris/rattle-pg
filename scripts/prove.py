#!/usr/bin/env python3
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""AnTT theorem + verdict driver and automated 6-mutation negative proof suite for `rattle-pg`."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RATTLE = Path(os.environ.get("RATTLE_ROOT", "/Users/dan/code/rattle"))

NEGATIVE_MUTATIONS = [
    ("query-before-auth", "else if state == S_READY_IDLE && event == EV_QUERY { PgFsmStep { next_state: S_IN_QUERY, ok: 1 } }", "else if state <= S_READY_IDLE && event == EV_QUERY { PgFsmStep { next_state: S_IN_QUERY, ok: 1 } }"),
    ("failed-tx-allows-query", "else if state == S_IN_TX && event == EV_QUERY { PgFsmStep { next_state: S_IN_TX, ok: 1 } }", "else if (state == S_IN_TX || state == S_IN_FAILED_TX) && event == EV_QUERY { PgFsmStep { next_state: S_IN_TX, ok: 1 } }"),
    ("param-count-mismatch", "if sql_placeholders == bound_params && bound_params <= MAX_PG_PARAMS { 1 } else { 0 }", "if bound_params <= MAX_PG_PARAMS { 1 } else { 0 }"),
    ("pool-over-checkout", "if checked_out < max_conns { PoolStep { next_checked_out: checked_out + 1, ok: 1 } }", "if checked_out <= max_conns { PoolStep { next_checked_out: checked_out + 1, ok: 1 } }"),
    ("scram-low-iterations", "if iters >= MIN_SCRAM_ITERS && iters <= MAX_SCRAM_ITERS { 1 } else { 0 }", "if iters >= 100 && iters <= MAX_SCRAM_ITERS { 1 } else { 0 }"),
    ("msg-len-underflow", "if len >= MIN_PG_MSG_LEN && len <= MAX_PG_MSG_LEN { 1 } else { 0 }", "if len <= MAX_PG_MSG_LEN { 1 } else { 0 }"),
]


def run_prove(source: Path, proof: Path, output: Path, crate_name: str, target: str, rattle_root: Path, threads: int, expect_fail: bool = False) -> bool:
    prove_script = rattle_root / "rattle" / "bootstrap" / "macos" / "prove_macos.py"
    rattle_bin = rattle_root / "build" / "rattle"
    logic_cache = rattle_root / "build" / "logic-cache"
    work_dir = ROOT / "build" / "verify" / f"{crate_name}-{target}"
    work_dir.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()
    cmd = [
        sys.executable, str(prove_script),
        "--rattle", str(rattle_bin), "--logic-cache", str(logic_cache),
        "--work", str(work_dir), "--crate-name", crate_name, "--target", target,
        "-j", str(threads), "--proof", f"Lib.antt={proof.resolve()}",
        str(source.resolve()), str(output.resolve()),
    ]
    res = subprocess.run(cmd, capture_output=expect_fail, text=True)
    if expect_fail:
        rejected = res.returncode != 0 and not output.exists()
        if rejected:
            print(f"[negative-proof] PASS: AnTT rejected mutated `{crate_name}` (exit={res.returncode}, no binary emitted)")
            return True
        print(f"[negative-proof] FAIL: AnTT unexpectedly accepted `{crate_name}`!", file=sys.stderr)
        print(res.stdout + res.stderr, file=sys.stderr)
        return False
    if res.returncode != 0:
        raise SystemExit(res.returncode)
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="arm64-macos", choices=["arm64-macos", "aarch64-linux", "x86_64-linux"])
    ap.add_argument("--negative", action="store_true")
    ap.add_argument("-j", "--threads", type=int, default=8)
    args = ap.parse_args()

    src = ROOT / "crates" / "core" / "tests" / "verify_pg_core.rt"
    proof = ROOT / "crates" / "core" / "tests" / "proofs.antt"
    out = ROOT / "build" / f"rattle_pg_verify_core-{args.target}"
    run_prove(src, proof, out, "rattle_pg_verify_core", args.target, DEFAULT_RATTLE, args.threads, expect_fail=False)

    if args.negative:
        text = src.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory(prefix="rattle-pg-neg-") as tmp:
            for label, old, new in NEGATIVE_MUTATIONS:
                assert old in text, f"mutation target missing: {label}"
                mut = Path(tmp) / f"{label}.rt"
                mut_out = Path(tmp) / f"{label}.bin"
                mut.write_text(text.replace(old, new, 1), encoding="utf-8")
                print(f"[negative-proof] testing mutation `{label}` ...", flush=True)
                if not run_prove(mut, proof, mut_out, f"neg_{label}", args.target, DEFAULT_RATTLE, args.threads, expect_fail=True):
                    raise SystemExit(1)
        print(f"[negative-proof] ALL {len(NEGATIVE_MUTATIONS)}/{len(NEGATIVE_MUTATIONS)} NEGATIVE MUTATIONS REJECTED FOR {args.target}!")


if __name__ == "__main__":
    main()
