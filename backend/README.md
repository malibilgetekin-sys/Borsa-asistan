# BIST Assistant backend gateway (integration foundation)

This dependency-free gateway is a tested boundary between a licensed market-data adapter and the Android client. It is **not yet a Matriks connector**. It deliberately reports `provider_connected: false` until a real provider adapter is configured.

## Run locally

```sh
cd backend
export CLIENT_API_TOKEN='use-a-long-random-secret'
export INGEST_API_TOKEN='use-a-different-long-random-secret'
python3 server.py
```

Health: `GET /health` (no auth). Client API: `Authorization: Bearer $CLIENT_API_TOKEN`.
- `GET /v1/status`
- `GET /v1/market/THYAO`

Private ingestion endpoints require `Authorization: Bearer $INGEST_API_TOKEN`:
- `POST /internal/v1/quote`
- `POST /internal/v1/order-book`
- `POST /internal/v1/trade`

All ingested market data must be marked `status: LIVE`, carry millisecond exchange and receive timestamps, and be no older than `MAX_MARKET_DATA_AGE_MS`. Order books require 25 strictly ordered levels on both sides. Unknown aggressor side remains `UNKNOWN`; it is never guessed from the book.

## Tests

```sh
python3 -m unittest -v test_server.py
```

## Matriks connection boundary

The official Matriks Analist flow uses JWT authentication, Discovery, Symbols metadata, Topach topic/endpoint discovery, MQTT subscriptions and Protobuf message decoding. Endpoint and QoS can be account/entitlement-dependent. Protobuf schema files and account-specific CRM/test credentials must be supplied by Matriks. Do not hard-code the example test endpoints or embed tokens in the Android APK.

Implement the vendor adapter as a separate process/module that:
1. obtains JWT through the authorized CRM flow;
2. discovers current endpoint/topic/QoS rather than hardcoding them;
3. subscribes only to licensed symbols/data types;
4. decodes official protobuf schemas;
5. normalizes provider timestamps and entitlement status;
6. POSTs normalized events to the private ingestion endpoints over TLS;
7. reconnects with bounded exponential backoff and detects stale feeds;
8. never logs credentials or republishes raw licensed data beyond the contract.

Before production, add persistent storage, rate limiting, TLS termination, secret manager, monitoring, push notification service, symbol master sync, corporate-action adjusted historical data and load tests. This server is a foundation only; it is not production-ready and does not connect to Matriks without credentials and schemas.

SQLite snapshot storage: set SNAPSHOT_DB only if licensed retention is permitted. Default is in-memory. Stale snapshots are withheld on reads; older updates are rejected. Trades remain in memory.

Experimental scan: configure BIST_SYMBOLS with licensed symbol master. Scores are uncalibrated, not buy/sell advice. Execution deduplication and live integration pending.

Alarm prototype: alarms.py evaluates long-position stop/target and three-tick proximity using a caller-supplied exchange tick ladder. Not wired to ingestion, scheduler or push delivery; no official tick table or live validation yet.

Alarm history: SQLite transition journal, duplicate suppression, terminal stop/target per unique alarm ID. Prototype only; no push delivery or ingestion wiring. A new position requires a new alarm ID.

Execution IDs: scanner requires provider-issued IDs; duplicates are counted once and conflicting duplicates suppress ranking. Vendor mapping remains unverified.

Experimental trailing.py: ATR-based long stop candidate, rounded down to caller-supplied valid exchange levels, never lowers existing stop. Not connected to live feeds or alarm evaluation; requires verified tick ladder and historical candle inputs. No calibrated multiplier or live strategy validation.

Experimental re-entry economics filter (reentry.py): separate buy/sell fees, executable price assumptions, positive savings and minimum 2:1 reward/risk. Recovery confirmation must be supplied externally; no live signal, integration or slippage model yet.

Experimental reversal.py compares two 30-second execution windows (minimum five unique trades each), requiring opposing flow and price confirmation. Thresholds are uncalibrated; not connected to server or live feed.

Experimental scan endpoint now includes independent reversal observations; full trade buffers suppress reversal detection because coverage is uncertain. Provider verification remains false.

Experimental position_monitor combines trailing stop and alarm evaluation. Caller must supply a complete contiguous exchange tick ladder, trusted fresh quote, ATR and persisted position state. Not wired to HTTP or push delivery.

Experimental reentry_monitor combines post-exit executed-flow reversal with fee-adjusted economics. Pure module only; no HTTP integration or verified live provider.

Decision gate: standalone research filter, not wired to server or Java engines. Requires independently verified point-in-time evidence. 180-day fundamental freshness and positive equity are provisional filters, not sector-calibrated.

PositionState: experimental SQLite persistence for stop/high-water/terminal state; not connected to HTTP ingestion or push. Caller must supply verified timestamps, session and price ladder.

PositionState now records alarm transitions atomically with position updates in position_events. This is a local event history, not a push delivery queue or server integration.

Terminal STOP/TARGET states end the alert plan only, not the actual holding. PositionState.pending_review lists plans awaiting manual review; no sale confirmation or order execution is implemented.

Position monitor rejects inconsistent high-water state and missing existing stop in supplied tick ladder. Tick ladder completeness still depends on verified exchange metadata.

Position dispatch boundary added; explicit caller supplies source, ATR, price ladder and session status. Not connected to HTTP ingest; batch updates are per-position transactions.

Gateway quote hook is disabled by default. Trusted in-process adapter must configure it; quote storage and position updates are separate transactions. Identical retry requires original received timestamp. No live provider or push delivery configured.

PositionPipeline independently rejects quotes without explicit LIVE status, including direct adapter calls. Provider entitlement and actual latency still require verification.
