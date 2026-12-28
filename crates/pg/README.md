# `rattle_pg`

Pure-Rattle, zero-C, AnTT-verified async PostgreSQL Wire Protocol v3.0 driver with RFC 7677 SCRAM-SHA-256 authentication, `SSLRequest` → `rattle_tls` TLS 1.3 upgrade, extended parameterized queries, and bounded connection pooling.

## Verification

```sh
maraca shake --brief
maraca test
```

Part of [danieljohnmorris/rattle-pg](https://github.com/danieljohnmorris/rattle-pg).
