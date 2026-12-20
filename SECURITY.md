# Security Policy

## AnTT Verification Boundary

`rattle-pg` formally proves the PostgreSQL Wire Protocol v3.0 state machine, extended-query parameter-count matching, bounded connection pool accounting, SCRAM-SHA-256 minimum iteration count (`>= 4096`), and frame length bounds in `rattle_pg_core` (`0 axioms`, `0 holes`, verified across `arm64-macos`, `aarch64-linux`, and `x86_64-linux` with 18/18 negative mutations rejected).

**What IS formally proved:**
- Zero queries or commits can be dispatched before `AuthenticationOk` or while in `InFailedTx` (requires `ROLLBACK`).
- Extended-query `Bind` rejects any mismatch between `$1..$N` placeholders and bound parameters; parameters are sent out-of-band as length-prefixed PG v3 binary/text values, never interpolated into SQL strings.
- Pool checkouts never exceed `max_conns` and checkins never underflow.
- SCRAM challenges with `< 4096` iterations and PG frames `< 4` or `> 16 MiB` are strictly rejected.

**What is outside the AnTT proof boundary (runtime / KAT tested):**
- PBKDF2-HMAC-SHA256 & SCRAM-SHA-256 constant-time signature comparison (verified via official RFC 7677 §3 and RFC 6070 KAT vectors + live `postgres:16-alpine` interop).
- TLS 1.3 X.509 CA chain validation (delegated to `rattle-tls`; verify certificates appropriately for untrusted networks).
- Server-side SQL permissions, RLS policies, and OS kernel TCP sockets.

## Reporting a Vulnerability

Please report security issues privately via GitHub Security Advisories on `danieljohnmorris/rattle-pg`.
