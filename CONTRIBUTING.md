# Contributing to `rattle-pg`

Thank you for contributing to `rattle-pg`.

## Engineering & Proof Rules

1. **Plain `.rt` crate roots only** — no `.rs` source files.
2. **Crate LOC budget** — every crate under `crates/*/src/` must remain strictly `<= 1,000 LOC` (`python3 scripts/ci_check.py`).
3. **Zero C / zero FFI axioms / zero `unsafe` pinning** — keep `rattle_pg_core` free of OS dependencies and preserve stock Rattle `0.1.0` compatibility for `maraca.dev` verification.
4. **Zero proof cheating** — never add `axioms`, `sorry`, `admit`, `postulate`, or weaken `ensures` clauses. Every new proved law must ship with a negative mutation test in `scripts/prove.py`.

## Local Verification

```bash
python3 scripts/ci_check.py
python3 scripts/prove.py --target arm64-macos --negative
python3 scripts/build.py tests/test_scram_kat.rt --target arm64-macos -o build/test_scram_kat && build/test_scram_kat
bash scripts/test_postgres_docker.sh
```
