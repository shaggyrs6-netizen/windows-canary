"""Windows Canary, Claude feed and sample alerts."""
import hashlib
import sys
import time
from pathlib import Path

from PySide6.QtCore import QLockFile, QSettings, QStandardPaths
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QLabel, QPushButton,
    QVBoxLayout, QWidget,
)


class SamplePanel(QWidget):
    def __init__(self, settings, icon, notifications):
        super().__init__()
        self.settings = settings
        self.notifications = notifications
        self.setWindowIcon(icon)
        layout = QVBoxLayout(self)
        heading = QLabel("Sample broadband")
        font = heading.font()
        font.setPointSize(16)
        heading.setFont(font)
        layout.addWidget(heading)
        self.status = QLabel()
        layout.addWidget(self.status)
        self.active = False
        self.show_status()
        self.favourite = self.preference("Favourite", "favourite", layout)
        self.alerts = self.preference("Enable incident alerts", "alerts", layout)
        for label, callback in [
            ("Replay sample incident", self.replay),
            ("Reset sample", self.reset),
            ("Send test notification", self.test_notification),
        ]:
            button = QPushButton(label)
            button.clicked.connect(callback)
            layout.addWidget(button)
        layout.addStretch()

    def preference(self, label, key, layout):
        box = QCheckBox(label)
        box.setChecked(self.settings.value(key, False, type=bool))
        def save(value):
            self.settings.setValue(key, value)
            self.settings.sync()
        box.toggled.connect(save)
        layout.addWidget(box)
        return box

    def show_status(self):
        status = "Sample incident · connections interrupted" if self.active else "Sample baseline · no reported incidents"
        self.status.setText(status)

    def replay(self):
        if self.active:
            return
        self.active = True
        self.show_status()
        if self.alerts.isChecked():
            self.notifications.send(self.status.text())

    def reset(self):
        self.active = False
        self.show_status()

    def test_notification(self):
        self.notifications.send("Test notification · sample incident", [("GitHub", "https://www.githubstatus.com/")])

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Windows Canary")
    app.setQuitOnLastWindowClosed(False)
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)) / "prototype"
    folder.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(folder / "session.lock"))
    channel = "WindowsCanary-" + hashlib.sha256(str(folder).encode()).hexdigest()[:24]
    if not lock.tryLock(0):
        for _ in range(30):
            client = QLocalSocket()
            client.connectToServer(channel)
            if client.waitForConnected(100):
                if sys.platform == "win32":
                    import ctypes
                    pid, _, _ = lock.getLockInfo()
                    if pid > 0:
                        ctypes.windll.user32.AllowSetForegroundWindow(pid)
                client.write(b"open")
                client.flush()
                client.waitForReadyRead(1500)
                return 0 if bytes(client.readAll()) == b"opened" else 1
            time.sleep(.1)
        return 1
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.UserAccessOption)
    QLocalServer.removeServer(channel)
    if not server.listen(channel):
        return 1
    settings = QSettings(str(folder / "preferences.ini"), QSettings.Format.IniFormat)
    icon = QIcon(str(Path(__file__).with_name("notification-icon.png")))
    # Embedded Windows Python isolates sys.path from the entry script.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from dashboard import Dashboard
    panel = Dashboard(settings, icon, SamplePanel)
    def accept():
        while server.hasPendingConnections():
            socket = server.nextPendingConnection()
            def open_request(sock=socket):
                if sock.bytesAvailable() < 4:
                    return
                if bytes(sock.read(4)) == b"open":
                    panel.open_panel()
                    sock.write(b"opened")
                    sock.flush()
                sock.disconnectFromServer()
            socket.readyRead.connect(open_request)
            socket.disconnected.connect(socket.deleteLater)
            open_request()
    server.newConnection.connect(accept)
    panel.open_panel()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
