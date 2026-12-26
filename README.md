# Regional Failover Simulator

Failover describes what happens when the preferred destination is no longer healthy. This local simulator replays explicit region states and accounts for periods in which no option is available.

[![Tests](https://github.com/Ykpern/regional-failover-simulator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/regional-failover-simulator/actions/workflows/tests.yml)

## Start with a reproducible request

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/regional-failover-simulator.git
cd regional-failover-simulator
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Recovery records are distinct from routing

The region router selects a healthy candidate with the smallest configured latency. The independent recovery timeline tracks selection changes and opens an outage when every region is down, closing the interval when a region recovers.

The route selector evaluates the eligible regions at each event. Outage tracking opens only when none remain healthy and closes on recovery; a faster alternative changing availability does not automatically imply downtime.

### Region selection and outage recovery

The recovery timeline opens an outage if every candidate is unavailable, tracks changes and closes the interval when a healthy region returns.

```mermaid
flowchart TD
    A["Initial region inventory"] --> B["Apply next time-ordered health update"]
    B --> C{"Healthy region exists?"}
    C -->|Yes| D["Select lowest-latency healthy region"]
    D --> E{"Outage currently open?"}
    E -->|Yes| F["Close outage and calculate duration"]
    E -->|No| G["Keep service available"]
    C -->|No| H{"Outage already open?"}
    H -->|No| I["Set outage start"]
    H -->|Yes| J["Preserve outage start"]
    F --> K["Record selection and change flag"]
    G --> K
    I --> K
    J --> K
    K --> L{"More events?"}
    L -->|Yes| B
    L -->|No| M["Return downtime intervals and open outage"]
```

## A brief interval with neither region available

The two-region fixture starts with healthy routes of different latencies, alternates health changes and includes a period when neither can serve. The report records three route changes and the recovery timeline closes its one-unit outage.

`regions` contains names, health and latency; `events` specifies time-stamped health changes.

Fixture: [`examples/scenario.json`](examples/scenario.json). Fields — `regions`: array (2 items; object); `events`: array (3 items; object).

- Core routing-change count: `3` (`route_changes`)
- Closed outage durations in sample time units: `1` (`engineering_analysis.total_downtime`)
- Start of an ongoing outage, if any: `null` (`engineering_analysis.open_outage`)

## Local service and batch requests

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

## Regression and integration checks

[`test_recovery_timeline.py`](test_recovery_timeline.py) checks the sample invariants, including:

```python
self.assertEqual(report['total_downtime'], 1)
self.assertIsNone(report['open_outage'])
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_region_router.py
python test_failover_report.py
python test_server.py
python test_recovery_timeline.py
python test_client.py
python test_batch_runner.py
```

## Implementation entry points

- [`region_router.py`](region_router.py) — Choose healthy lowest-latency route. Code: `choose`, `simulate`.
- [`failover_report.py`](failover_report.py) — Availability and downtime report (scenario orchestration). Code: `base_run`, `run`.
- [`recovery_timeline.py`](recovery_timeline.py) — Track recovery intervals. Code: `analyze`.

## Exercise another request sequence

Mark the initially preferred region down, then all regions down and recover one.

## Deployment boundaries

This is not a multi-region deployment, DNS integration or real availability test; latency and event times are supplied.
