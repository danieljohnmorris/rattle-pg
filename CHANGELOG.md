# Changelog

All notable changes to `rattle-pg` are documented in this file.

## [0.2.0] - 2026-12-29

### Added
- **`rattle_pg_core` (`35/35 ★ full_spec`, `A+ 100/100` on `maraca.dev`):**
  - Asynchronous `NotificationResponse` (`'A'`) codec (`MSG_NOTIFICATION`, `PgNotification`, `decode_notification`) with AnTT specs and proofs.
  - Strict SQL identifier validator (`is_valid_pg_ident`) proved exact in AnTT for safe `LISTEN`/`UNLISTEN` channel validation.
- **`rattle_pg`:**
  - Richer typed `PgRow` decoders: `get_i32`, `get_bytes` (PostgreSQL `\x` hex escape + raw binary), `get_uuid` (RFC 4122 36-char hex + 16-byte binary), and `get_json` (JSON/JSONB v1 prefix stripping).
  - First-class async `LISTEN`/`NOTIFY` support: automatic buffering of asynchronous `'A'` frames during active queries (`take_notifications`), plus `listen`, `unlisten`, and `next_notification`.
  - Connection liveness probe `PgClient::ping()` (`SELECT 1`) and `PgPool::checkout_healthy()` discarding dead or dirty idle connections before returning them.

## [0.1.0] - 2026-12-20

### Added
- **`rattle_pg_core` (`447 LOC`, zero OS deps, `#![total]` AnTT-proved):**
  - Proved PostgreSQL Wire Protocol v3.0 connection & transaction FSM (`S_START` -> `S_AUTH` -> `S_READY_IDLE` <-> `S_IN_QUERY` / `S_IN_TX` / `S_IN_FAILED_TX` -> `S_CLOSED`), proving zero pre-auth queries, `InFailedTx` rejection until `ROLLBACK`, and absorbing `Closed`.
  - Proved extended-query parameter-binding count equality (`validate_bind_params`: `$N` placeholders == bound params `<= 65535`), preventing SQL text interpolation.
  - Proved bounded pool accounting (`pool_checkout` / `pool_checkin`: `checked_out <= max_conns`, zero underflow/double-return).
  - Proved RFC 7677 SCRAM-SHA-256 iteration bounds (`4096..=1_000_000`) and PG v3 frame length bounds (`4..=16_777_216`).
  - Zero-`unsafe` wire codec (`SSLRequest`, `StartupMessage`, `SASL*`, `Parse`/`Bind`/`Describe`/`Execute`/`Sync`, `RowDescription`, `DataRow`, `ErrorResponse`).
  - Standalone AnTT verification kernel (`verify_pg_core.rt`, `0 axioms`, `0 holes`) with **18/18 negative mutations rejected** across `arm64-macos`, `aarch64-linux` (0 LSE, `FROM scratch`), and `x86_64-linux`.
- **`rattle_pg` (`660 LOC`, pure Rattle, zero C):**
  - RFC 2898 `PBKDF2-HMAC-SHA256` & RFC 5802 / RFC 7677 `SCRAM-SHA-256` authenticator verified byte-for-byte against official RFC 7677 §3 KAT vectors.
  - Generic `PgClient<S>` supporting `AsyncTcpStream`, `SSLRequest` -> `rattle_tls::TlsStream` TLS 1.3 upgrade, and deterministic `SimTcpStream` (`SimCluster` partition/heal).
  - Parameterized `query_params`, `begin`/`commit`/`rollback`, and bounded `PgPool<S>` verified live against `postgres:16-alpine`.
