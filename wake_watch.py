"""Read-only console observer for the physical Windows standby test."""
import datetime as dt
import json
from pathlib import Path
import time

from PySide6.QtCore import QCoreApplication, QSettings, QStandardPaths


def stamp(seconds):
    return dt.datetime.fromtimestamp(seconds).astimezone().isoformat(timespec="seconds")


def observe(settings):
    settings.sync()
    state = json.loads(settings.value("directory/state", "{}"))
    if not state.get("background", True):
        raise SystemExit("Enable background checks in Canary before starting the test.")
    if not any(entry.get("checked") for entry in state.get("sources", {}).values()):
        raise SystemExit("Wait for a successful check in Canary before recording the baseline.")
    baseline = time.time()
    last = state.get("lastFeedBatch", {}).get("started", 0)
    print("Baseline", stamp(baseline), flush=True)
    for key, entry in sorted(state.get("sources", {}).items()):
        if entry.get("checked"):
            print(key, stamp(entry["checked"]))
    print("Leave Canary closed in the tray. Recording batches until Ctrl+C.", flush=True)
    while True:
        time.sleep(1)
        settings.sync()
        state = json.loads(settings.value("directory/state", "{}"))
        batch = state.get("lastFeedBatch", {})
        if batch.get("started", 0) <= last:
            continue
        last = batch["started"]
        kind = "automatic" if batch["automatic"] else "foreground"
        print(f"{kind} | started {stamp(last)} | finished {stamp(batch['finished'])} | "
              f"{batch['successful']} successful feeds", flush=True)


if __name__ == "__main__":
    app = QCoreApplication([])
    app.setApplicationName("Windows Canary")
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    try:
        observe(QSettings(str(folder / "prototype/preferences.ini"), QSettings.IniFormat))
    except KeyboardInterrupt:
        pass
