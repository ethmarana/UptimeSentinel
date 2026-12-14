from urllib.request import urlopen
from time import perf_counter, sleep 
from urllib.error import URLError, HTTPError
from datetime import datetime, timezone
from uuid import uuid4
from pathlib import Path
import subprocess
import json

Path("diagnostics").mkdir(exist_ok=True)

total_checks = 0
successful_checks = 0
total_latency_ms = 0.0
consecutive_failures = 0
incident_open = False 
incident_start = None

while True: 

    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    start = perf_counter() 

    try:
        with urlopen("http://127.0.0.1:8000", timeout=2) as response:
            elapsed_ms = (perf_counter() - start) * 1000

            #hash map to store data values for log files 

            record = {
                "timestamp": timestamp,
                "status": response.status,
                "latency": elapsed_ms,
                "error": None
            }

            print(record["timestamp"], record["status"], record["latency"], "ms")

    except HTTPError as error:

        #hash map to store data values for log files 

        record = {
             "timestamp": timestamp,
             "status": error.code,
             "latency": None,
             "error": str(error.reason)
        }
        print(record)





    except TimeoutError:
        record = {
            "timestamp": timestamp,
            "status": None,
            "latency": None,
            "error": "Request timed out"
        }
        print(record)







    except URLError as error:

        #hash map to store data values for log files 

        record = {
             "timestamp": timestamp,
             "status": None,
             "latency": None,
             "error": str(error.reason)
        }
        print(record)

    with open("checks.jsonl", "a", encoding="utf-8") as log_file: 
        log_file.write(json.dumps(record) + "\n")
        
    total_checks += 1

    if record["error"] is None:
        successful_checks += 1
        total_latency_ms += record["latency"]
        consecutive_failures = 0
    else: 
        consecutive_failures += 1

    print("Consecutive failures:", consecutive_failures)





#incident opening

    if consecutive_failures >= 2 and not incident_open: 
        incident_open = True
        incident_start = perf_counter()
        incident_id = str(uuid4())

        incident_record = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "incident_id": incident_id,
            "event": "opened",
            "error": record["error"],
            "duration_seconds": None
        }

        with open("incidents.jsonl", "a", encoding="utf-8") as incident_file:
            incident_file.write(json.dumps(incident_record) + "\n")

        print("INCIDENT OPENED")

        try:
            with open(f"diagnostics/{incident_id}.log", "w", encoding="utf-8") as diagnostic_file: 
                subprocess.run(
                    ["bash", "diagnostics.sh"],
                    stdout=diagnostic_file,
                    stderr=subprocess.STDOUT,
                    timeout=5,
                    check=True
                )
        except (subprocess.SubprocessError, OSError) as diagnostic_error:
            print("Diagnostics failed:", diagnostic_error)

    elif record["error"] is None and incident_open:
        outage_seconds = perf_counter() - incident_start
        incident_open = False 
        incident_start = None

        resolution_record = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "incident_id": incident_id,
            "event": "resolved",
            "error": None,
            "duration_seconds": outage_seconds
        }

        with open("incidents.jsonl", "a", encoding="utf-8") as incident_file:
            incident_file.write(json.dumps(resolution_record) + "\n")

        print("INCIDENT RESOLVED after", outage_seconds, "seconds")








    availability_pct = successful_checks / total_checks * 100
    print("Availability:", availability_pct, "%")

    if successful_checks > 0:
        average_latency_ms = total_latency_ms / successful_checks 
        print("Average successful latency:", average_latency_ms, "ms")

    sleep(2)