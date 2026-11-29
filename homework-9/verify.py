#!/usr/bin/env python3
import json
import subprocess
import time
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "evidence"
OUT.mkdir(exist_ok=True)

service = subprocess.check_output(
    ["kubectl", "get", "service", "-n", "envoy-gateway-system",
     "-l", "gateway.envoyproxy.io/owning-gateway-name=dh9-gateway", "-o", "name"],
    text=True,
)
service = next((s for s in service.splitlines() if s.startswith("service/")), None)
if service is None:
    raise RuntimeError("Envoy Service для dh9-gateway не найден")
with (OUT / "port-forward.log").open("w") as log:
    forward = subprocess.Popen(
        ["kubectl", "port-forward", "-n", "envoy-gateway-system", service, "18889:80"],
        stdout=log, stderr=subprocess.STDOUT,
    )
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen("http://127.0.0.1:18889/version", timeout=1)
                break
            except Exception:
                time.sleep(0.2)
        else:
            raise RuntimeError("Gateway port-forward не запустился")

        counts = Counter()
        with (OUT / "responses.tsv").open("w") as output:
            output.write("request\tversion\tpod\n")
            for number in range(1, 201):
                with urllib.request.urlopen("http://127.0.0.1:18889/version", timeout=5) as response:
                    data = json.load(response)
                version = data["version"]
                if version not in ("v1", "v2"):
                    raise RuntimeError(f"Неизвестная версия в запросе {number}: {data}")
                counts[version] += 1
                output.write(f"{number}\t{version}\t{data['pod']}\n")
        summary = {"requests": 200, "v1": counts["v1"], "v2": counts["v2"],
                   "v1_percent": counts["v1"] / 2, "v2_percent": counts["v2"] / 2}
        (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    finally:
        forward.terminate()
        forward.wait(timeout=5)
