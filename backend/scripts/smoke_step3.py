"""Real HTTP smoke flow; starts its own server with disposable storage only.

Run from backend: ./.venv312/Scripts/python.exe -m scripts.smoke_step3
Add --serve to keep the isolated server available for browser review on port 8013.
"""
import argparse
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

import httpx
from openpyxl import load_workbook
from tests.dxf_factory import build_plan


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--serve", action="store_true")
    options = args.parse_args()
    port = 8013
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", port))  # Never connect to an unknown existing app.
    temp = Path(tempfile.mkdtemp(prefix="cad2boq_step3_live_"))
    env = dict(os.environ, DATABASE_URL=f"sqlite:///{(temp / 'test.db').as_posix()}",
               UPLOAD_DIR=str(temp / "uploads"), SAMPLE_DXF_DIR=str(temp / "samples"))
    env["PYTHONUNBUFFERED"] = "1"
    log = (temp / "server.log").open("w", encoding="utf-8")
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app",
                                "--host", "127.0.0.1", "--port", str(port)],
                               cwd=Path(__file__).resolve().parents[1], env=env,
                               stdout=log, stderr=subprocess.STDOUT)
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{port}/api", timeout=20, trust_env=False) as client:
            deadline = time.monotonic() + 20
            while True:
                try:
                    if client.get("/health").status_code == 200:
                        break
                except httpx.TransportError:
                    pass
                if process.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError(f"Server startup failed; see {temp / 'server.log'}")
                time.sleep(.1)

            def checked(method, url, status=200, **kwargs):
                response = client.request(method, url, **kwargs)
                assert response.status_code == status, response.text
                print(f"{method} {url} -> {status}", flush=True)
                return response

            drawing = checked("POST", "/drawings/upload", files={"file": ("live.dxf", build_plan("mm"), "application/dxf")}).json()
            did = drawing["id"]
            base = f"/drawings/{did}"
            checked("POST", base + "/process")
            conflict = checked("GET", base + "/boq", 409).json()
            # Fixture: 5 walls + 2 rooms + 2 doors + 2 windows = 11 elements.
            assert len(conflict["pending_element_ids"]) == 11
            checked("GET", base + "/export/excel", 409)
            els = checked("GET", base + "/elements").json()["elements"]
            for el in els:
                checked("POST", f"/elements/{el['id']}/verify", json={"verified_by": "live-reviewer"})
            out = checked("POST", base + "/boq/generate").json()
            assert next(i for i in out["items"] if i["sr_no"] == 1)["quantity"] == 20.7
            wall = next(e for e in els if e["type"] == "wall" and e["measurements"]["length"] == 9)
            checked("PATCH", f"/elements/{wall['id']}", json={"measurements": {"height": 3.5}, "performed_by": "live-reviewer"})
            stale = checked("GET", base + "/boq").json()
            assert stale["boq_stale"] is True
            assert next(i for i in stale["items"] if i["sr_no"] == 1)["quantity"] == 20.7
            checked("GET", base + "/export/excel", 409)
            out = checked("POST", base + "/boq/generate").json()
            assert next(i for i in out["items"] if i["sr_no"] == 1)["quantity"] == 21.735
            workbook = load_workbook(io.BytesIO(checked("GET", base + "/export/excel").content))
            assert workbook["Bill of Quantities"]["D5"].value == 21.735
            trace = checked("GET", base + "/traceability").json()
            assert next(e for e in trace["items"] if e["element_id"] == wall["element_id"])["quantity"] == 7.245
            print("PASS: gross wall BOQ 20.7 -> 21.735 m3; edited wall 7.245 m3; Excel matches.", flush=True)
            if options.serve:
                # Leave a NEW pending drawing for the browser acceptance path.
                browser = checked("POST", "/drawings/upload", files={"file": ("browser-review.dxf", build_plan("mm"), "application/dxf")}).json()
                checked("POST", f"/drawings/{browser['id']}/process")
                print(f"Browser drawing ID: {browser['id']}; isolated backend http://127.0.0.1:{port}", flush=True)
                print(f"Disposable storage: {temp}", flush=True)
                process.wait()
    finally:
        process.terminate()
        process.wait(timeout=10)
        log.close()


if __name__ == "__main__":
    main()
