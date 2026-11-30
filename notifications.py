"""Native Windows notifications with protocol buttons for provider status pages."""
import os
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

from PySide6.QtCore import QObject, QProcess, Signal

import feeds

APP_ID = "WiredDifferently.WindowsCanary"
# The command is constant. Incident text and URLs travel as XML on stdin.
SHOW = r"""
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = New-Object System.Text.UTF8Encoding($false)
$null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime]
$xml = [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType=WindowsRuntime]::new()
$xml.LoadXml([Console]::In.ReadToEnd())
$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('WiredDifferently.WindowsCanary').Show($toast)
"""


class Notifications(QObject):
    failed = Signal(str)

    def send(self, body, services=()):
        root = Element("toast")
        binding = SubElement(SubElement(root, "visual"), "binding", template="ToastGeneric")
        SubElement(binding, "text").text = "Windows Canary"
        SubElement(binding, "text").text = body
        SubElement(binding, "image", placement="appLogoOverride",
                   src=Path(__file__).with_name("notification-icon.png").as_uri())
        if services:
            actions = SubElement(root, "actions")
            for name, url in services[:5]:
                label = "Open status page" if len(services) == 1 else f"Open {name}"
                SubElement(actions, "action", activationType="protocol", content=label,
                           arguments=feeds.service_url(url))
        child = QProcess(self)
        powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        child.setProgram(str(powershell))
        child.setArguments(["-NoLogo", "-NoProfile", "-NonInteractive", "-Command", SHOW])
        def write():
            child.write(tostring(root, encoding="utf-8"))
            child.closeWriteChannel()
        def finish(code, _):
            if code:
                self.failed.emit("Windows could not display the notification.")
            child.deleteLater()
        child.started.connect(write)
        child.finished.connect(finish)
        child.errorOccurred.connect(lambda _: self.failed.emit("Windows notification service unavailable."))
        child.start()
