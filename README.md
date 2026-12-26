# Regional Failover Simulator

[![Tests](https://github.com/Ykpern/regional-failover-simulator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/regional-failover-simulator/actions/workflows/tests.yml)

Failover describes what happens when the preferred destination is no longer healthy. This local simulator replays explicit region states and accounts for periods in which no option is available.

## How it works

The region router selects a healthy candidate with the smallest configured latency. The independent recovery timeline tracks selection changes and opens an outage when every region is down, closing the interval when a region recovers.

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

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/regional-failover-simulator.git
cd regional-failover-simulator
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`regions` contains names, health and latency; `events` specifies time-stamped health changes.

| Field | Shape in the fixture |
| --- | --- |
| `regions` | array (2 items; object) |
| `events` | array (3 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "regions": [
    {
      "name": "a",
      "healthy": true,
      "latency": 20
    },
    {
      "name": "b",
      "healthy": true,
      "latency": 40
    }
  ],
  "events": [
    {
      "time": 1,
      "region": "a",
      "healthy": false
    },
    {
      "time": 2,
      "region": "b",
      "healthy": false
    },
    {
      "time": 3,
      "region": "a",
      "healthy": true
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `route_changes` | Core routing-change count | `3` |
| `engineering_analysis.total_downtime` | Closed outage durations in sample time units | `1` |
| `engineering_analysis.open_outage` | Start of an ongoing outage, if any | `null` |

The `engineering_analysis` section comes from `recovery_timeline.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Mark the initially preferred region down, then all regions down and recover one.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`region_router.py`](region_router.py) | Choose healthy lowest-latency route. |
| [`failover_report.py`](failover_report.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`recovery_timeline.py`](recovery_timeline.py) | Track recovery intervals. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `recovery_timeline.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_recovery_timeline.py`](test_recovery_timeline.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['total_downtime'], 1)
self.assertIsNone(report['open_outage'])
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_region_router.py
python test_failover_report.py
python test_server.py
python test_recovery_timeline.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

This is not a multi-region deployment, DNS integration or real availability test; latency and event times are supplied.
