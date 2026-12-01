"""Manual Windows Canary release checks. Tags follow Semantic Versioning."""
import json
import re
import subprocess
from threading import Thread

from PySide6.QtCore import QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

import feeds

REPOSITORY = "shaggyrs6-netizen/windows-canary"
NUMBER = r"(0|[1-9][0-9]*)"
IDENTIFIERS = r"[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*"
TAG = re.compile(rf"v?{NUMBER}\.{NUMBER}\.{NUMBER}(?:-({IDENTIFIERS}))?(?:\+{IDENTIFIERS})?")


def version_key(tag):
    match = TAG.fullmatch(tag)
    if not match:
        return None
    major, minor, patch, prerelease = match.groups()
    parts = []
    for part in prerelease.split(".") if prerelease else ():
        if part.isdigit():
            if len(part) > 1 and part.startswith("0"):
                return None
            parts.append((0, int(part)))
        else:
            parts.append((1, part))
    return int(major), int(minor), int(patch), prerelease is None, tuple(parts)


def latest_release():
    best = None
    page = 1
    while True:
        data = feeds.fetch(f"https://api.github.com/repos/{REPOSITORY}/releases?per_page=100&page={page}")
        releases = json.loads(data)
        if not isinstance(releases, list):
            raise ValueError("Unexpected release response")
        for release in releases:
            if not isinstance(release, dict) or not isinstance(release.get("tag_name"), str):
                raise ValueError("Invalid release entry")
            if release.get("draft") is not False:
                continue
            tag = release["tag_name"]
            key = version_key(tag)
            if key and (best is None or key > best[0]):
                best = key, tag
        if len(releases) < 100:
            return best
        page += 1


class UpdateCheck(QWidget):
    finished = Signal(object, bool)

    def __init__(self, installed):
        super().__init__()
        self.installed = version_key(installed)
        self.tag = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.check = QPushButton("Check for updates")
        self.result = QLabel()
        self.result.setWordWrap(True)
        self.open = QPushButton("View release on GitHub")
        layout.addWidget(self.check)
        layout.addWidget(self.result)
        layout.addWidget(self.open)
        self.result.hide()
        self.open.hide()
        self.check.clicked.connect(self.start_check)
        self.open.clicked.connect(self.open_release)
        self.finished.connect(self.show_result)

    def start_check(self):
        self.check.setEnabled(False)
        self.tag = None
        self.open.hide()
        self.result.setText("Checking GitHub for releases…")
        self.result.show()

        def worker():
            try:
                latest = latest_release()
            except (OSError, subprocess.TimeoutExpired, ValueError):
                self.finished.emit(None, True)
            else:
                self.finished.emit(latest, False)

        Thread(target=worker, daemon=True).start()

    def show_result(self, latest, failed):
        self.check.setEnabled(True)
        if failed:
            message = "Couldn’t check GitHub. Try again later."
        elif self.installed is None:
            message = "The installed version could not be read."
        elif latest is None:
            message = "No versioned releases found."
        elif latest[0] > self.installed:
            self.tag = latest[1]
            message = f"Update available: {self.tag.removeprefix('v')}"
            self.open.show()
        else:
            message = "You’re up to date." if latest[0] == self.installed else "This build is newer than the published release."
        self.result.setText(message)

    def open_release(self):
        if self.tag:
            QDesktopServices.openUrl(QUrl(f"https://github.com/{REPOSITORY}/releases/tag/{self.tag}"))
