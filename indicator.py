"""Omarchy Canary v0.4.3 bar indicator, drawn at Windows tray sizes."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

COLOURS = {"neutral": "#ffcf50", "green": "#7fce8e", "amber": "#f0b65a",
           "red": "#f47777", "unknown": "#b3a0e8"}


def indicator(rows, now):
    selected = [r for r in rows if r.get("alert")]
    known = [r for r in selected if r["healthKnown"] and now - r["checked"] <= 900]
    affected = [r for r in known if r["active"]]
    awaiting = [r for r in known if r["missingActive"]]
    notices = [r for r in selected if r.get("noticeOnly") and r.get("checkSucceeded") and now - r["checked"] <= 900]
    unknown = [r for r in selected if r not in known and r not in notices]
    stale = sum(bool(r["missingActive"] or r["cachedActive"] and r in unknown) for r in selected)
    level, detail = "neutral", "No services selected for alerts"
    if affected:
        level = "amber" if len(affected) == 1 else "red"
        detail = f"{len(affected)} selected service{'s' if len(affected) > 1 else ''} affected"
        if unknown:
            detail += f" · {len(unknown)} without current status"
    elif unknown:
        level = "unknown"
        count = len(unknown)
        detail = f"Status unavailable for {count} selected service{'s' if count > 1 else ''}"
    elif awaiting:
        detail = "Feeds checked · previous incidents awaiting confirmation"
    elif known:
        level = "green"
        detail = "No active incidents reported for selected status feeds" if notices else "No active incidents reported for selected services"
    elif notices:
        detail = "Public notices checked"
    if stale:
        detail += f" · {stale} cached incident feed{'s' if stale > 1 else ''}"
    lines = [r["name"] for r in affected] + ["Unavailable: " + r["name"] for r in unknown]
    lines.extend("Awaiting confirmation: " + r["name"] for r in awaiting)
    return level, bool(stale), "\n".join([detail, *lines])


def bird(level, stale):
    icon = QIcon()
    for size in (16, 20, 24, 32, 48, 64):
        pix = QPixmap(size, size)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(size / 24, size / 24)
        ink = QColor(COLOURS[level])
        path = QPainterPath()
        path.moveTo(2,16.8)
        path.lineTo(6.7,12.5)
        path.cubicTo(8.2,10.2,11.3,10.1,13.2,10)
        path.cubicTo(13.2,7.6,14.6,5.8,16.9,5.8)
        path.cubicTo(18.6,5.8,19.8,6.7,20.2,8.1)
        path.lineTo(23,9.4)
        path.lineTo(20.2,10.5)
        path.cubicTo(19.9,14.9,16.7,17.8,12.3,17.8)
        path.cubicTo(10.1,17.8,8.5,17.4,7,16.8)
        path.lineTo(2.7,18.4)
        path.closeSubpath()
        p.fillPath(path, ink)
        leg = QPainterPath()
        leg.moveTo(13,17)
        leg.lineTo(14.4,20.2)
        leg.lineTo(17,20.2)
        p.strokePath(leg,QPen(ink,1.6,Qt.SolidLine,Qt.RoundCap))
        p.setCompositionMode(QPainter.CompositionMode_DestinationOut)
        p.setPen(Qt.NoPen)
        p.setBrush(ink)
        p.drawEllipse(QRectF(16.7,7.8,1.8,1.8))
        wing = QPainterPath()
        wing.moveTo(9.1,14.4)
        wing.quadTo(12.4,15.2,15.2,12.6)
        p.strokePath(wing,QPen(ink,1.25,Qt.SolidLine,Qt.RoundCap))
        if stale:
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            p.setBrush(QColor(COLOURS["unknown"]))
            p.drawEllipse(QRectF(3,3,4,4))
        p.end()
        icon.addPixmap(pix)
    return icon
