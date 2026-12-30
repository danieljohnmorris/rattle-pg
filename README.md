<p align="center">
  <img src="docs/assets/banner.svg" alt="rattle-pg — AnTT-verified async PostgreSQL v3 + SCRAM-SHA-256 + TLS 1.3 driver" width="100%">
</p>

<p align="center">
  <a href="https://github.com/danieljohnmorris/rattle-pg/actions/workflows/ci.yml"><img src="https://github.com/danieljohnmorris/rattle-pg/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://maraca.dev/#/seeds/rattle_pg_core"><img src="https://maraca.dev/badge/rattle_pg_core.svg" alt="rattle_pg_core proof"></a>
  <a href="https://maraca.dev/#/seeds/rattle_pg_core"><img src="https://maraca.dev/badge/rattle_pg_core.svg?metric=score" alt="rattle_pg_core score"></a>
  <a href="https://maraca.dev/#/seeds/rattle_pg"><img src="https://maraca.dev/badge/rattle_pg.svg" alt="rattle_pg proof"></a>
  <a href="https://maraca.dev/#/seeds/rattle_pg"><img src="https://maraca.dev/badge/rattle_pg.svg?metric=score" alt="rattle_pg score"></a>
  <a href="https://danieljohnmorris.github.io/rattle-pg/"><img src="https://img.shields.io/badge/docs-rattle--pg-1D5B8C" alt="Docs"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-4B525C" alt="Apache-2.0"></a>
</p>

# rattle-pg

**Pure-Rattle, zero-C, AnTT-verified async PostgreSQL Wire Protocol v3.0 + SCRAM-SHA-256 + TLS 1.3 driver built on [`rattle-async`](https://github.com/danieljohnmorris/rattle-async) and [`rattle-tls`](https://github.com/danieljohnmorris/rattle-tls).**

- **Documentation:** [danieljohnmorris.github.io/rattle-pg](https://danieljohnmorris.github.io/rattle-pg/)
- **Registry:** `maraca add rattle_pg` (or zero-OS-dep `rattle_pg_core`)

---

## Why `rattle-pg`?

| Property | Guarantee |
| :--- | :--- |
| **Transaction & Auth FSM** | AnTT-proved `#![total]` 7-state FSM (`pg_fsm_step`): zero queries before `AuthenticationOk`, `InFailedTx` strictly rejects queries & commits until `ROLLBACK`, `Closed` is absorbing. |
| **Protocol-Level SQLi Safety** | Proved `validate_bind_params`: extended-query `Bind` rejects any mismatch between `$1..$N` placeholders and bound parameters; values never interpolate into SQL text. |
| **Bounded Connection Pool** | Proved `pool_checkout` & `pool_checkin`: active checkouts never exceed `max_conns` and checkins never underflow. |
| **RFC 7677 SCRAM-SHA-256** | Pure-Rattle PBKDF2-HMAC-SHA256 + SCRAM-SHA-256 verified byte-for-byte against official RFC 7677 §3 KAT vectors & live `postgres:16-alpine`. |
| **TLS 1.3 `SSLRequest` Upgrade** | Native zero-`unsafe` `PgClient::connect_tls` upgrades sockets directly into `rattle-tls v0.2.0` (`TLS_AES_128_GCM_SHA256` / `ChaCha20-Poly1305`). |
| **Deterministic Chaos Testing** | Generic over `AsyncRead + AsyncWrite`: runs unmodified over `AsyncTcpStream`, `TlsStream`, and `SimCluster` with partition/heal testing. |

---

## Quickstart

```rust
use rattle_async::net::SocketAddrV4;
use rattle_async::Runtime;
use rattle_pg::{PgClient, PgPool, PgValue};

let rt = Runtime::new_current_thread()?;
rt.block_on_with(|h| async move {
    let tcp = h.tcp_connect(SocketAddrV4::localhost(5432)).await?;
    let mut pg = PgClient::connect(tcp, "rattle", "secret", "appdb", "clientNonce2026").await?;

    let rows = pg.query_params(
        "SELECT id, name FROM users WHERE id = $1",
        &[PgValue::Int32(42)],
    ).await?;

    pg.begin().await?;
    pg.query_params("UPDATE users SET score = $1 WHERE id = $2", &[PgValue::Int32(100), PgValue::Int32(42)]).await?;
    pg.commit().await?;
    pg.close().await
})
```

---

## Architecture & Crate Budget

Every crate uses a plain `.rt` root, zero C code, zero `unsafe` pinning, and strictly `<= 1,000 LOC`:

| Crate | LOC | OS Deps | Role |
| :--- | ---: | :--- | :--- |
| `crates/core` (`rattle_pg_core`) | 447 | None | `#![total]` AnTT-proved PG v3 FSM, bind-count, pool & frame-length laws + zero-`unsafe` wire codec |
| `crates/pg` (`rattle_pg`) | 660 | Async/TLS | Pure-Rattle RFC 7677 SCRAM-SHA-256, `PgClient<S>` (with `connect_tls`), and bounded `PgPool<S>` |

---

## AnTT Formal Verification & Negative Mutation Gate

`crates/core/tests/verify_pg_core.rt` compiles with `#![total]`, **`0 axioms`**, and **`0 holes`** across all 3 targets, and every proved law is actively guarded against proof regressions by 6 automated negative mutations (`18/18` rejected across all 3 targets with zero binary emitted):

| Law (`rattle_pg_core`) | Proved Property | Negative Mutation Guard | Result |
| :--- | :--- | :--- | :---: |
| `pg_fsm_step` | `(state < 2) × (event == 2) -> ok == 0` | `query-before-auth` | **REJECTED (3/3)** |
| `pg_fsm_step` | `(state == 5) × (event == 2) -> ok == 0` | `failed-tx-allows-query` | **REJECTED (3/3)** |
| `validate_bind_params` | `(ok == 1) <-> (placeholders == bound <= 65535)` | `param-count-mismatch` | **REJECTED (3/3)** |
| `pool_checkout` / `pool_checkin` | `next <= max_conns`, zero underflow | `pool-over-checkout` | **REJECTED (3/3)** |
| `validate_scram_iterations` | `4096 <= iters <= 1_000_000` | `scram-low-iterations` | **REJECTED (3/3)** |
| `validate_pg_msg_len` | `4 <= len <= 16_777_216` | `msg-len-underflow` | **REJECTED (3/3)** |

### Verification Gates

| Target | AnTT Kernel | Negative Suite | Binary / Runtime Gate |
| :--- | :--- | :--- | :--- |
| `arm64-macos` | `0 axioms`, `0 holes` | 6/6 rejected | `codesign -v -v` valid; live Docker `postgres:16-alpine` SCRAM-SHA-256 + 16 pooled queries PASS |
| `aarch64-linux` | `0 axioms`, `0 holes` | 6/6 rejected | Static-PIE (`0 PT_INTERP`), **0 LSE opcodes** (Cortex-A53 safe), `FROM scratch` Docker exit `0` |
| `x86_64-linux` | `0 axioms`, `0 holes` | 6/6 rejected | Static-PIE ELF64 emitted cleanly |

---

## Run Locally

```bash
# Guardrails & LOC check
python3 scripts/ci_check.py

# AnTT formal proof + 6-mutation negative test
python3 scripts/prove.py --target arm64-macos --negative

# Official RFC 7677 §3 SCRAM-SHA-256 + RFC 6070 PBKDF2 KAT vectors
python3 scripts/build.py tests/test_scram_kat.rt --target arm64-macos -o build/test_scram_kat && build/test_scram_kat

# Live ephemeral PostgreSQL 16 (SCRAM-SHA-256) + SimCluster TLS 1.3 integration test
bash scripts/test_postgres_docker.sh
```

---

## Rattle Verified Stack

| Crate | Purpose | Docs |
| :--- | :--- | :--- |
| [`rattle-async`](https://github.com/danieljohnmorris/rattle-async) | 6-mode Tokio-grade async runtime (`LocalIoUring`, `Kqueue`, `Epoll`, `SimCluster`) | [docs](https://danieljohnmorris.github.io/rattle-async/) |
| [`rattle-cli`](https://github.com/danieljohnmorris/rattle-cli) | Zero-dep AnTT-verified CLI & subcommand parser | [docs](https://danieljohnmorris.github.io/rattle-cli/) |
| [`rattle-tls`](https://github.com/danieljohnmorris/rattle-tls) | Pure-Rattle TLS 1.3 (AES-128-GCM, ChaCha20-Poly1305, ALPN, OpenSSL interop) | [docs](https://danieljohnmorris.github.io/rattle-tls/) |
| [`rattle-h2`](https://github.com/danieljohnmorris/rattle-h2) | AnTT-verified HTTP/2 (Rapid-Reset proved) + WebSocket + `curl --http2` interop | [docs](https://danieljohnmorris.github.io/rattle-h2/) |
| **`rattle-pg`** | **AnTT-verified async PostgreSQL v3 + SCRAM-SHA-256 + TLS 1.3 driver** | **[docs](https://danieljohnmorris.github.io/rattle-pg/)** |
| [`rattle-web`](https://github.com/danieljohnmorris/rattle-web) | AnTT-verified async HTTP/1.1 + HTTPS/2 + WebSocket web framework | [docs](https://danieljohnmorris.github.io/rattle-web/) |
| [`rattle-sqlite`](https://github.com/danieljohnmorris/rattle-sqlite) | Pure-Rattle AnTT-verified SQLite3 v3 B-tree reader & writer | [docs](https://danieljohnmorris.github.io/rattle-sqlite/) |
| [`rattle-prop`](https://github.com/danieljohnmorris/rattle-prop) | AnTT-verified property testing, terminating shrinking & `SimCluster` chaos fuzzing | [docs](https://danieljohnmorris.github.io/rattle-prop/) |

Licensed under the [Apache License, Version 2.0](LICENSE).
