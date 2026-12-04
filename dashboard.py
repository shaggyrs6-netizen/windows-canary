from pathlib import Path
import copy
import datetime as dt
import json
import time
import unicodedata
from threading import Thread

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QHBoxLayout, QInputDialog, QLabel,
    QLineEdit, QMenu, QMessageBox, QPushButton, QSystemTrayIcon, QTabWidget,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

import feeds
from notifications import Notifications
from indicator import bird, indicator
from updates import UpdateCheck


def normal(text):
    return "".join(ch for ch in unicodedata.normalize("NFD", text.casefold())
                   if not unicodedata.combining(ch))


def button(layout, text, function):
    control = QPushButton(text)
    control.clicked.connect(function)
    layout.addWidget(control)
    return control


def read_settings(settings):
    if settings.contains("directory/state"):
        state = json.loads(settings.value("directory/state"))
        state.setdefault("background", True)
        return state
    cache = json.loads(settings.value("claude/cache", "{}"))
    return {"sources": {"claude": cache} if cache else {},
            "alerts": ["claude"] if settings.value("claude/alerts", False, type=bool) else [],
            "favourites": sorted(set(feeds.DEFAULT_FAVOURITES) | {"claude"}) if cache else list(feeds.DEFAULT_FAVOURITES),
            "background": settings.value("claude/background", True, type=bool)}


class Dashboard(QWidget):
    completed = Signal(object, str)
    custom_ready = Signal(str, str, object, object, object)

    def __init__(self, settings, icon, sample_panel):
        super().__init__()
        self.settings = settings
        self.state = read_settings(settings)
        self.busy = False
        self.pending = None
        self.icons = {}
        self.setWindowTitle("Windows Canary")
        self.setWindowIcon(icon)
        self.resize(700, 615)
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        layout.addLayout(top)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.PlainText)
        top.addWidget(self.summary, 1)
        self.check = button(top, "Check now", lambda: self.refresh("refresh"))
        self.prompt = QWidget()
        prompt_layout = QHBoxLayout(self.prompt)
        prompt_layout.setContentsMargins(0, 0, 0, 0)
        prompt_layout.addWidget(QLabel("Alerts are enabled. Background checks are off."))
        button(prompt_layout, "Turn on background checks",
               lambda: self.toggles["background"].setChecked(True))
        layout.addWidget(self.prompt)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self.main_page, self.directory = QWidget(), QWidget()
        self.tabs.addTab(self.main_page, "My services")
        self.tabs.addTab(self.directory, "Directory")
        self.lists = []
        for page in (self.main_page, self.directory):
            column = QVBoxLayout(page)
            if page is self.directory:
                filters = QHBoxLayout()
                column.addLayout(filters)
                self.country = QComboBox()
                self.country.setEditable(True)
                self.country.setInsertPolicy(QComboBox.NoInsert)
                self.country.setAccessibleName("Provider country")
                for code, name in sorted(feeds.COUNTRIES.items(), key=lambda pair: pair[1]):
                    self.country.addItem(name, code)
                self.country.setCurrentIndex(self.country.findData(self.state.get("country", "US")))
                filters.addWidget(QLabel("Country"))
                filters.addWidget(self.country)
                self.category = QComboBox()
                self.category.setAccessibleName("Service category")
                filters.addWidget(self.category)
                self.search = QLineEdit()
                self.search.setPlaceholderText("Search providers, names or aliases")
                self.search.setAccessibleName("Search providers")
                column.addWidget(self.search)
            tree = QTreeWidget()
            tree.setHeaderLabels(["Service", "Status", "Source"])
            tree.setRootIsDecorated(False)
            tree.setColumnWidth(0, 185)
            tree.setColumnWidth(1, 235)
            column.addWidget(tree)
            detail = QLabel()
            detail.setTextFormat(Qt.PlainText)
            detail.setWordWrap(True)
            column.addWidget(detail)
            actions = QHBoxLayout()
            column.addLayout(actions)
            controls = [button(actions, label, lambda _, t=tree, op=op: self.action(t, op))
                        for label, op in (("Favourite", "star"), ("Alerts", "alert"),
                                          ("Open page", "open"), ("Provider alerts", "help"),
                                          ("Remove", "remove"))]
            self.lists.append((tree, detail, controls))
            tree.currentItemChanged.connect(lambda *_, t=tree: self.selection(t))
            tree.itemDoubleClicked.connect(lambda *_, t=tree: self.action(t, "open"))
            if page is self.directory:
                self.add = button(column, "Add custom service", self.add_service)
            else:
                self.recent = QTreeWidget()
                self.recent.setHeaderLabels(["Resolved recently · 24h", "Service and time"])
                self.recent.setMaximumHeight(115)
                self.recent.setColumnWidth(0, 335)
                self.recent.itemActivated.connect(lambda item, _: QDesktopServices.openUrl(
                    QUrl(item.data(0, Qt.UserRole))))
                column.addWidget(self.recent)
        options = QWidget()
        settings_layout = QVBoxLayout(options)
        version = Path(__file__).with_name("VERSION").read_text().strip()
        settings_layout.addWidget(QLabel(f"Windows Canary {version}"))
        settings_layout.addWidget(UpdateCheck(version))
        self.tabs.addTab(options, "Settings")
        self.toggles = {}
        for key, label in (("background", "Check every 5 minutes while Canary is running"),
                           ("probe", "Check my internet connection"),
                           ("showAll", "Show all country services on the main panel"),
                           ("quiet", "Quiet hours · 10 pm to 8 am"),
                           ("snooze", "Snooze incident alerts for one hour")):
            box = QCheckBox(label)
            box.setChecked(self.state.get(key, 0) > time.time() if key == "snooze" else bool(self.state.get(key)))
            box.toggled.connect(lambda value, k=key: self.option(k, value))
            settings_layout.addWidget(box)
            self.toggles[key] = box
        button(settings_layout, "Preview tray colours", self.preview)
        settings_layout.addStretch()
        self.tray = QSystemTrayIcon(icon, self)
        self.notifications = Notifications(self)
        self.notifications.failed.connect(self.summary.setText)
        self.sample = sample_panel(settings, icon, self.notifications)
        self.tabs.addTab(self.sample, "Test alerts")
        self.menu = QMenu(self)
        self.menu.addAction("Open Windows Canary", self.open_panel)
        self.menu.addAction("Send test notification", self.sample.test_notification)
        self.menu.addAction("Quit Windows Canary", QApplication.quit)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.activate)
        self.tray.messageClicked.connect(self.open_panel)
        self.country.currentIndexChanged.connect(self.change_country)
        self.country.lineEdit().returnPressed.connect(self.pick_country_text)
        self.search.textChanged.connect(self.render)
        self.category.currentIndexChanged.connect(self.render)
        self.completed.connect(self.finish)
        self.custom_ready.connect(self.finish_custom)
        self.timer = QTimer(self)
        self.timer.setInterval(feeds.POLL_INTERVAL * 1000)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(lambda: self.refresh("poll"))
        if self.state.get("background"):
            self.timer.start()
        self.age = QTimer(self)
        self.age.timeout.connect(self.render)
        self.age.start(15000)
        self.preview_step = 0
        self.preview_timer = QTimer(self)
        self.preview_timer.timeout.connect(self.preview_tick)
        self.render()
        self.tray.show()

    def persist(self):
        self.settings.setValue("directory/state", json.dumps(self.state))
        self.settings.sync()

    def pick_country_text(self):
        text = normal(self.country.currentText().strip())
        aliases = {"uk": "GB", "great britain": "GB", "usa": "US", "america": "US", "turkey": "TR"}
        code = aliases.get(text, text.upper())
        if code not in feeds.COUNTRIES:
            names = [key for key, name in feeds.COUNTRIES.items() if normal(name).startswith(text)]
            code = names[0] if len(names) == 1 else self.state.get("country", "US")
        self.country.setCurrentIndex(self.country.findData(code))
        self.country.setEditText(feeds.COUNTRIES[code])

    def change_country(self, index):
        if index >= 0:
            self.state["country"] = self.country.itemData(index)
            self.persist()
            self.render()
            self.refresh("visit")

    def option(self, key, value):
        self.state[key] = (time.time() + 3600 if value else 0) if key == "snooze" else value
        if key == "probe" and not value:
            self.state["connection"] = "unchecked"
        self.persist()
        self.render()
        if key == "background":
            if value:
                self.timer.start()
                self.refresh("poll")
            else:
                self.timer.stop()
        elif key == "probe" and value:
            self.refresh("probe")

    def refresh(self, command):
        if command == "poll" and not self.state.get("background"):
            return
        if self.busy:
            if command != "poll" and self.pending != "refresh":
                self.pending = command
            return
        snapshot = copy.deepcopy(self.state)
        if command == "probe":
            snapshot["attempt"] = 0
        self.busy = True
        self.check.setEnabled(False)
        self.check.setText("Checking…")

        def worker():
            try:
                changes = []
                feeds.refresh(snapshot, command in ("refresh", "probe"), commit=changes.append,
                              selected_only=command == "poll" and not snapshot.get("showAll"),
                              reopen=command == "open", polling=command == "poll")
                self.completed.emit(next(iter(changes), None), "")
            except Exception as exc:
                self.completed.emit(None, str(exc))
        Thread(target=worker, daemon=True).start()

    def finish(self, apply, error):
        alerts = apply(self.state) if apply else []
        if apply:
            self.persist()
        muted = self.state.get("snooze", 0) > time.time() or (
            self.state.get("quiet") and dt.datetime.now().hour not in range(8, 22))
        if alerts and not muted:
            lines = [f"{name} · {change} · {row['title']}" for name, _, changes in alerts
                     for change, row in changes]
            self.notifications.send("\n".join(lines[:4]), [(name, url) for name, url, _ in alerts])
        self.busy = False
        self.check.setEnabled(True)
        self.check.setText("Check now")
        self.render()
        if error:
            self.summary.setText("Check failed · " + error)
        pending, self.pending = self.pending, None
        if pending:
            self.refresh(pending)

    def render(self, *_):
        model = feeds.view(self.state)
        self.prompt.setVisible(bool(self.state.get("alerts")) and not model["background"])
        rows = model["rows"]
        self.rows = {r["id"]: r for r in rows}
        now = time.time()
        level, stale, detail = indicator(rows, now)
        if not self.preview_timer.isActive():
            self.paint_indicator(level, stale, detail)
        text = detail.splitlines()[0]
        if model["attempt"]:
            text += "\nLast refresh attempt " + dt.datetime.fromtimestamp(model["attempt"]).strftime("%H:%M:%S")
        if model["allFeedsFailed"]:
            count = model["failedBatchSize"]
            if count:
                text += f"\n{count} status feed{'s' if count != 1 else ''} didn’t respond in the last feed check."
            else:
                text += "\nNo feeds responded in the last feed check."
        if model["probe"]:
            text += "\nConnection check: " + model["connection"]
        self.summary.setText(text)
        categories = ["All categories", *model["categories"]]
        if [self.category.itemText(i) for i in range(self.category.count())] != categories:
            previous = self.category.currentText()
            self.category.blockSignals(True)
            self.category.clear()
            self.category.addItems(categories)
            self.category.setCurrentIndex(max(0, self.category.findText(previous)))
            self.category.blockSignals(False)
        filtered = [r for r in rows if r["inDirectory"] and
                    (not self.category.currentIndex() or self.category.currentText() == r["category"]) and
                    normal(self.search.text().strip()) in normal(" ".join([
                        r["name"], r["sourceLabel"], r["status"], *r.get("aliases", [])]))]
        main = [r for r in rows if r.get("alert") or r["favourite"] or model["showAll"] and r["inDirectory"]]
        def affected(r):
            return (r["favourite"] or r.get("alert")) and r.get("active") and r.get("healthKnown") and now-r["checked"] <= 900
        main.sort(key=lambda r: not affected(r))
        for (tree, _, _), values in zip(self.lists, (main, filtered)):
            key = tree.currentItem().data(0, Qt.UserRole) if tree.currentItem() else None
            scroll = tree.verticalScrollBar().value()
            tree.blockSignals(True)
            tree.clear()
            for r in values:
                item = QTreeWidgetItem([r["name"], r["status"], r["sourceLabel"]])
                item.setData(0, Qt.UserRole, r["id"])
                tree.addTopLevelItem(item)
                if r["id"] == key:
                    tree.setCurrentItem(item)
            if not tree.currentItem() and values:
                tree.setCurrentItem(tree.topLevelItem(0))
            tree.verticalScrollBar().setValue(scroll)
            tree.blockSignals(False)
            self.selection(tree)
        self.recent.clear()
        for event in model["recoveries"]:
            when = dt.datetime.fromtimestamp(event["at"]).strftime("%H:%M")
            item = QTreeWidgetItem([event["title"], f"{event['name']} · {when}"])
            item.setData(0, Qt.UserRole, event["url"])
            self.recent.addTopLevelItem(item)
        self.recent.setVisible(bool(model["recoveries"]))
        box = self.toggles["snooze"]
        box.blockSignals(True)
        box.setChecked(model["snooze"])
        box.blockSignals(False)

    def paint_indicator(self, level, stale, detail):
        key = level, stale
        if key not in self.icons:
            self.icons[key] = bird(level, stale)
        self.tray.setIcon(self.icons[key])
        self.tray.setToolTip("Windows Canary · " + detail)

    def preview(self):
        self.preview_step = 0
        self.preview_timer.start(2000)
        self.preview_tick()

    def preview_tick(self):
        levels = ("green", "amber", "red", "unknown")
        if self.preview_step == len(levels):
            self.preview_timer.stop()
            self.render()
        else:
            level = levels[self.preview_step]
            self.paint_indicator(level, False, "Preview · " + level)
            self.preview_step += 1

    def selection(self, tree):
        _, detail, controls = next(group for group in self.lists if group[0] is tree)
        item = tree.currentItem()
        r = self.rows.get(item.data(0, Qt.UserRole)) if item else None
        for control in controls:
            control.setVisible(bool(r))
        if not r:
            detail.clear()
            return
        star, alert, _, help_button, remove = controls
        star.setText("Unstar" if r["favourite"] else "Add favourite")
        alert.setVisible(r["kind"] == "feed")
        alert.setText("Disable alerts" if r.get("alert") else "Enable alerts")
        help_button.setVisible(bool(r.get("alertHelp")))
        remove.setVisible(bool(r.get("custom")))
        checked = r.get("checked")
        name = r["name"] + " · " + r["category"]
        if checked:
            name += " · Last success " + dt.datetime.fromtimestamp(checked).strftime("%d %b %H:%M")
        detail.setText("\n".join([name, *[e["title"] for e in r["details"]]]))

    def action(self, tree, op):
        item = tree.currentItem()
        if not item:
            return
        key = item.data(0, Qt.UserRole)
        row = self.rows[key]
        if op in ("open", "help"):
            QDesktopServices.openUrl(QUrl(row["url" if op == "open" else "alertHelp"]))
            return
        favourites = feeds.favourite_ids(self.state)
        alerts = set(self.state.get("alerts", []))
        if op == "star":
            favourites.symmetric_difference_update([key])
        elif op == "alert":
            alerts.symmetric_difference_update([key])
            cache = self.state.get("sources", {}).get(key)
            if key in alerts and cache and time.time() - cache.get("checked", 0) > 900:
                cache["baselinePending"] = True
        elif op == "remove":
            if QMessageBox.question(self, "Remove custom service", f"Remove {row['name']} and its saved history?") != QMessageBox.Yes:
                return
            self.state["custom"].pop(key)
            self.state.get("sources", {}).pop(key, None)
            favourites.discard(key)
            alerts.discard(key)
        self.state.update(favourites=sorted(favourites), alerts=sorted(alerts))
        self.persist()
        self.render()

    def add_service(self):
        name, ok = QInputDialog.getText(self, "Add custom service", "Service name")
        if not ok or not name.strip():
            return
        address, ok = QInputDialog.getText(self, "Add custom service", "Public status page URL")
        if not ok:
            return
        try:
            url = feeds.service_url(address)
        except ValueError as error:
            QMessageBox.information(self, "Invalid address", str(error))
            return
        endpoint = feeds.statuspage_endpoint(url)
        key = next((k for k, (_, _, feed, page) in feeds.SOURCES.items()
                    if url in (feeds.service_url(feed), feeds.service_url(page))
                    or endpoint and endpoint == feeds.statuspage_endpoint(page)), None)
        self.add.setEnabled(False)
        def worker():
            events = None
            if endpoint and not key:
                events = next((result for _, result in feeds.completed_checks(
                    {"custom": (feeds.read_custom_feed, endpoint)}, 7)), None)
            self.custom_ready.emit(feeds.clean(name, 80), url, key, endpoint, events)
        Thread(target=worker, daemon=True).start()

    def finish_custom(self, name, url, key, endpoint, events):
        added = feeds.add_custom(self.state, key, name, url, endpoint, events)
        self.add.setEnabled(True)
        self.persist()
        self.tabs.setCurrentIndex(0)
        self.render()
        tree = self.lists[0][0]
        for i in range(tree.topLevelItemCount()):
            item = tree.topLevelItem(i)
            if item.data(0, Qt.UserRole) == added:
                tree.setCurrentItem(item)
                break

    def open_panel(self):
        self.tabs.setCurrentIndex(0)
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.refresh("open")

    def activate(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            if self.isVisible():
                self.hide()
            else:
                self.open_panel()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(event)
