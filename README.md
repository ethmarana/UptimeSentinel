# Uptime Sentinel

Lightweight terminal-based HTTP service monitor with latency tracking, automated incident detection, and Linux network diagnostics.

Uses Python to check HTTP endpoints, log results, and track incidents. Shell commands are integrated into the script to capture a network diagnostic using Bash and Linux utilities through incident reports after consecutive failures. 

## Features

- HTTP checks with a configurable endpoint and request timeout.
- Response status and latency tracking, plus availability calculated from successful checks.
- Handling for HTTP errors, timeouts, connection failures, and servers that disconnect without responding.
- Incident detection after two consecutive failures, with unique IDs and recovery tracking.
- Automatic diagnostic reports containing listening TCP sockets, network interfaces, and IPv4 routes.
- Persistent JSONL logs with UTC timestamps.

No third-party Python packages or database are required.

## Requirements

- Python 3.
- Linux with Bash and the `iproute2` utilities (`ss` and `ip`) for network diagnostics.
- Git to clone the repository.

The full monitoring and diagnostic workflow is intended for Linux. The diagnostic script uses commands that are not included with macOS by default.

## Quick start

Clone the repository:

```bash
git clone https://github.com/ethmarana/UptimeSentinel.git
cd UptimeSentinel
```

The default endpoint is `http://127.0.0.1:8000`. To try it locally, open two terminals in the repository directory.

**Terminal 1 — start a test HTTP server:**

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

**Terminal 2 — start the monitor:**

```bash
python3 monitor.py
```

The monitor prints check results, consecutive failure counts, availability, and average successful latency. Log files and the `diagnostics/` directory are created automatically.

Run the monitor from the repository directory so it can find `diagnostics.sh`. Press `Ctrl+C` in its terminal to stop it.

## Configuration

Settings are currently edited directly in `monitor.py`:

| Setting | Default | Where to change it |
| --- | --- | --- |
| Endpoint | `http://127.0.0.1:8000` | `service` |
| Request timeout | 2 seconds | `urlopen(..., timeout=2)` |
| Wait between checks | 2 seconds after each iteration | `sleep(2)` |
| Incident threshold | 2 consecutive failed checks | `consecutive_failures >= 2` |
| Diagnostic timeout | 5 seconds | `subprocess.run(..., timeout=5)` |

For example, change the endpoint near the top of `monitor.py`:

```python
service = "https://example.com"
```

The socket diagnostic is separately configured for local port `8000` in `diagnostics.sh`. If you monitor another local port, update that filter too. For a remote endpoint, the diagnostic commands still report the state of the machine running the monitor.

## Incident behavior

1. A failed check increments the consecutive failure count.
2. Two consecutive failures open an incident and assign it a UUID.
3. A diagnostic report is collected once when that incident opens.
4. Further failures keep the same incident open.
5. The first successful check resets the failure count and resolves the incident using the same ID.

A single failure followed by a successful check does not open an incident.

## Logs

| Output | Contents |
| --- | --- |
| `checks.jsonl` | One JSON object per check: timestamp, HTTP status, latency, and error. |
| `incidents.jsonl` | Incident opening and resolution events, linked by incident ID. |
| `diagnostics/<incident_id>.log` | Standard output and error output from the diagnostic script. |

Files are written relative to the directory where the monitor is started. JSONL logs are appended to across runs. Generated logs are excluded by `.gitignore`.

The following records use illustrative values.

**Successful check** (`latency` is in milliseconds):

```json
{"timestamp":"2026-12-14T12:00:00+00:00","status":200,"latency":1.24,"error":null}
```

Failed checks have `latency: null`. Their `status` contains an HTTP error code if one was received, or `null` if no HTTP response was available.

**Incident opening and resolution** (two lines from the same JSONL file):

```jsonl
{"timestamp":"2026-12-14T12:00:04+00:00","incident_id":"e03573f4-6759-4912-a101-39c688ac4de5","event":"opened","error":"[Errno 111] Connection refused","duration_seconds":null}
{"timestamp":"2026-12-14T12:00:10+00:00","incident_id":"e03573f4-6759-4912-a101-39c688ac4de5","event":"resolved","error":null,"duration_seconds":6.0}
```

## Network diagnostics

When an incident opens, `diagnostics.sh` runs these commands:

| Command | Purpose |
| --- | --- |
| `ss -ltnp 'sport = :8000'` | Show listening TCP sockets on local port 8000 and associated processes when permissions allow. |
| `ip -brief address` | Show network interfaces, their states, and assigned IP addresses. |
| `ip route` | Show the IPv4 routing table, including the default gateway when configured. |

These reports collect evidence for troubleshooting. They do not automatically identify the root cause of an outage. If diagnostics fail, the monitor reports the error and continues checking the endpoint.

## Test an outage

With the test server and monitor running:

1. Stop only the test server with `Ctrl+C` in Terminal 1.
2. Let the monitor record two consecutive failures. It should print `INCIDENT OPENED`.
3. Check that `incidents.jsonl` contains an opening event and a report appears in `diagnostics/`.
4. Leave the server stopped for a few more checks. No additional incident should open during the same outage.
5. Restart the test server using the same command. The next successful check should print `INCIDENT RESOLVED` and log a resolution with the original incident ID.

Inspect the latest records from another terminal in the repository directory:

```bash
tail -n 5 checks.jsonl
tail -n 5 incidents.jsonl
ls diagnostics/
```


