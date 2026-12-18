#Lightweight HTTP service monitor with latency tracking, automated incident detection, and Linux network diagnostics
#Uses python using urllib to check endpoints and generate requests and errors, then a shell script to gather network diagnostics

from urllib.request import urlopen
from time import perf_counter, sleep 
from urllib.error import URLError, HTTPError
from datetime import datetime, timezone
from uuid import uuid4
from pathlib import Path
from http.client import RemoteDisconnected
import subprocess
import json

#Put service that needs to be monitored here, with default as the device's own port 
service = "http://127.0.0.1:8000"

#creates folder to hold the network diagnostic report during an incident

Path("diagnostics").mkdir(exist_ok=True)

#variable instantiation for loop checks

#checks used for calculations 
total_checks = 0
successful_checks = 0

#latency variable
total_latency_ms = 0.0

#incident / failure variables 
consecutive_failures = 0
incident_open = False 
incident_start = None

#continous loop to constantly monitor the service

while True: 

    #for each check, take a snapshot of the current time

    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    start = perf_counter() 

    #sends an HTTP request to the service while tracking and calculating the latency 

    try:
        with urlopen(service, timeout=2) as response:
            elapsed_ms = (perf_counter() - start) * 1000

            #hash map to store data values for log files 

            record = {
                "timestamp": timestamp,
                "status": response.status,
                "latency": elapsed_ms,
                "error": None
            }

            #prints records to the terminal 

            print(record["timestamp"], record["status"], record["latency"], "ms")

    #HTTP error, server returns an error status 
    #Ex: 404 Not Found, 500 Internal Server Error 

    except HTTPError as error:

        #hash map to store data values for log files 

        record = {
             "timestamp": timestamp,
             "status": error.code,
             "latency": None,
             "error": str(error.reason)
        }
        print(record)



    #Timeout error exception, operation is taking longer than the allowed amount of time 

    except TimeoutError:

        #hash map to store data values for log files 

        record = {
            "timestamp": timestamp,
            "status": None,
            "latency": None,
            "error": "Request timed out"
        }
        print(record)

    #server closes connection without sending HTTP response 
    except RemoteDisconnected as error:
        record = {
            "timestamp": timestamp,
            "status": None,
            "latency": None,
            "error": str(error)
        }
        print(record)




    #python has a problem accessing the server ex: DNS failure, connection refused 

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



    #if there are two or more errors in a row, an incident report opens 

    if consecutive_failures >= 2 and not incident_open: 
        incident_open = True
        incident_start = perf_counter()

        #each incident is given its own unique incident ID 
        
        incident_id = str(uuid4())

        #hash map to store the incident data 

        incident_record = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "incident_id": incident_id,
            "event": "opened",
            "error": record["error"],
            "duration_seconds": None
        }

        #writes the incident data into the incidents.jsonl file 

        with open("incidents.jsonl", "a", encoding="utf-8") as incident_file:
            incident_file.write(json.dumps(incident_record) + "\n")

        print("INCIDENT OPENED")

        try:

        #in the diagnostic folder, the incidents are given their own file that reports the network diagnostics 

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


    #logic when an incident is resolved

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

    #calculations for the availability of the service, prints the percentange to the terminal

    availability_pct = successful_checks / total_checks * 100
    print("Availability:", availability_pct, "%")

    if successful_checks > 0:
        average_latency_ms = total_latency_ms / successful_checks 
        print("Average successful latency:", average_latency_ms, "ms")

    #test requests are sent every ~2 seconds with headroom for latency 

    sleep(0.1)