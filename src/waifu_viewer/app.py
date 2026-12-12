#!/usr/bin/env python3
import io
import json
import os
import queue
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import (
    Qt, QTimer, QSettings, QUrl, QPropertyAnimation, QEasingCurve, QRectF, Property, QPoint,
    QStandardPaths,
)
from PySide6.QtGui import (
    QPixmap, QImage, QDesktopServices, QShortcut, QKeySequence, QIcon, QFont, QPainter,
    QFontDatabase,
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QLabel, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QComboBox, QStatusBar, QMessageBox, QCheckBox, QSizePolicy, QGraphicsEffect,
)

UA = "waifu-viewer/1.2 (local app)"


def _base_dir():
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return Path(__file__).resolve().parent


ASSETS = _base_dir() / "assets"
ICON = str(ASSETS / "icon.png")
LOGO = ICON
CHEVRON = str(ASSETS / "chevron.png")
FONT_FILE = str(ASSETS / "VarelaRound-Regular.ttf")
_pics = QStandardPaths.writableLocation(QStandardPaths.PicturesLocation) or os.path.expanduser("~")
SAVE_DIR = os.path.join(_pics, "Waifu")
BATCH = 100
MAX_PAGE = 60
TARGET_BUFFER = 6
MAX_INFLIGHT = 3

MODES = [
    ("Только SFW", "general"),
    ("18+ разрешены", "mix"),
    ("Только 18+", "explicit"),
]

BASE_TAG = "1girl"
FLOWERS = "\n".join(["✿", "❀", "✾", "✽", "❁"] * 4)

IMG_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
AI_RE = re.compile(
    r"ai[-_]?generated|ai[-_]?assisted|ai[-_]?generation|novelai|stable[-_]?diffusion|"
    r"midjourney|dall[-_ ]?e|imagen|nijijourney|generated",
    re.I,
)

KAWAII_QSS = """
* { font-family: "Varela Round"; }
QMainWindow { background: #ffe9f4; }
QWidget { color: #4a0f31; font-size: 14px; }
QWidget#central { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #ffe9f4, stop:1 #ffd2e9); }
QPushButton {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #ffb6d9, stop:1 #ff86bf);
    color: #ffffff; font-weight: 700; border: 2px solid #ffffff;
    border-radius: 16px; padding: 6px 14px; margin: 1px;
}
QPushButton:hover { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #ffc7e2, stop:1 #ff9ccb); }
QPushButton:pressed { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #ff8fc0, stop:1 #f06aa8); }
QPushButton:disabled { background: #f3cfe0; color: #ffffff; }
QComboBox {
    background: #fff5fa; border: 2px solid #ff9ecb; border-radius: 12px;
    padding: 4px 28px 4px 12px; min-height: 22px;
}
QComboBox:hover { border-color: #ff6fb0; }
QComboBox::drop-down { border: none; background: transparent; width: 26px; }
QComboBox::down-arrow {
    image: url({{CHEVRON}});
    width: 12px; height: 12px;
}
QComboBox QAbstractItemView {
    background: #fff5fa; selection-background-color: #ff9ecb;
    border: 1px solid #ff9ecb; outline: none; color: #4a0f31;
}
QCheckBox { spacing: 8px; }
QCheckBox::indicator {
    width: 18px; height: 18px; border-radius: 6px;
    border: 2px solid #ff8fc0; background: #fff5fa;
}
QCheckBox::indicator:checked { background: #ff6fb0; border-color: #ff6fb0; }
QLabel#view {
    background: #fffafd; border: 3px dashed #ffb6d9;
    border-radius: 18px; color: #c76a97; font-size: 15px;
}
QStatusBar { background: #ffe3ef; color: #5a1240; }
QStatusBar::item { border: none; }
QLabel#sideFlowers {
    color: #ff7fbf; font-size: 18px; background: transparent; border: none;
}
""".replace("{{CHEVRON}}", CHEVRON)


def http_get(url, timeout=25, referer=None):
    headers = {"User-Agent": UA, "Accept": "*/*"}
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def to_pixmap(data):
    img = QImage()
    if img.loadFromData(data) and not img.isNull():
        return QPixmap.fromImage(img)
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(data)).convert("RGBA")
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        if img.loadFromData(buf.getvalue()) and not img.isNull():
            return QPixmap.fromImage(img)
    except Exception:
        pass
    return QPixmap()


def ext_ok(u):
    return os.path.splitext(urllib.parse.urlparse(u).path)[1].lower() in IMG_EXT


def ai_from_tags(tags):
    return bool(AI_RE.search(" ".join(tags or [])))


# ---------------- providers ----------------

def fetch_danbooru(rating, tags, no_ai):
    for attempt in range(5):
        toks = list(tags)
        if len(toks) == 1:
            toks = [f"rating:{rating}"] + toks
        qs = urllib.parse.urlencode({"tags": " ".join(toks), "limit": BATCH,
                                     "page": random.randint(1, MAX_PAGE)})
        try:
            data = json.loads(http_get(f"https://danbooru.donmai.us/posts.json?{qs}"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(2 + attempt * 2)
                continue
            raise
        if isinstance(data, dict):
            raise RuntimeError(data.get("message") or "Danbooru error")
        out = []
        for p in data:
            u = p.get("large_file_url") or p.get("file_url")
            if not u or not ext_ok(u) or p.get("is_banned") or p.get("is_deleted"):
                continue
            r = {"g": "general", "s": "sensitive", "e": "explicit"}.get(p.get("rating"))
            if r != rating:
                continue
            tl = (p.get("tag_string") or "").split()
            ai = ai_from_tags(tl)
            if no_ai and ai:
                continue
            out.append({"url": u, "rating": r, "tags": tl, "is_ai": ai,
                        "source_url": p.get("source") or "", "origin": "Danbooru",
                        "artist": (p.get("tag_string_artist") or "").replace("_", " ")})
        if out:
            random.shuffle(out)
            return out
        time.sleep(0.3)
    return []


def fetch_safebooru(tags, no_ai):
    for attempt in range(5):
        qs = urllib.parse.urlencode({"page": "dapi", "s": "post", "q": "index", "json": 1,
                                     "limit": BATCH, "pid": random.randint(0, 50),
                                     "tags": " ".join(tags)})
        try:
            data = json.loads(http_get(f"https://safebooru.org/index.php?{qs}"))
        except Exception:
            time.sleep(0.3)
            continue
        if not isinstance(data, list):
            time.sleep(0.3)
            continue
        out = []
        for p in data:
            u = p.get("sample_url") or p.get("file_url")
            if not u or not ext_ok(u):
                continue
            r = {"general": "general", "safe": "general",
                 "questionable": "sensitive", "explicit": "explicit"}.get((p.get("rating") or "").lower(), "general")
            if r != "general":
                continue
            tl = (p.get("tags") or "").split()
            ai = ai_from_tags(tl)
            if no_ai and ai:
                continue
            out.append({"url": u, "rating": "general", "tags": tl, "is_ai": ai,
                        "source_url": p.get("source") or "", "origin": "Safebooru",
                        "artist": ""})
        if out:
            random.shuffle(out)
            return out
        time.sleep(0.3)
    return []


def fetch_nekosapi(rating):
    for attempt in range(4):
        qs = urllib.parse.urlencode({"rating": "safe" if rating == "general" else "explicit", "limit": 40})
        try:
            data = json.loads(http_get(f"https://api.nekosapi.com/v4/images/random?{qs}"))
        except Exception:
            time.sleep(0.4)
            continue
        if not isinstance(data, list):
            time.sleep(0.4)
            continue
        out = []
        for it in data:
            u = it.get("url")
            if not u or not ext_ok(u):
                continue
            r = {"safe": "general", "suggestive": "sensitive",
                 "borderline": "sensitive", "explicit": "explicit"}.get(it.get("rating"))
            if r != rating:
                continue
            out.append({"url": u, "rating": r, "tags": it.get("tags", []), "is_ai": False,
                        "source_url": "", "origin": "NekosAPI",
                        "artist": it.get("artist_name") or ""})
        if out:
            random.shuffle(out)
            return out
        time.sleep(0.4)
    return []


def fetch_nekosbest():
    try:
        data = json.loads(http_get("https://nekos.best/api/v2/neko?amount=20"))
    except Exception:
        return []
    out = []
    for it in data.get("results", []):
        u = it.get("url")
        if u and ext_ok(u):
            out.append({"url": u, "rating": "general", "tags": [], "is_ai": False,
                        "source_url": it.get("source_url") or "", "origin": "nekos.best",
                        "artist": it.get("artist_name") or ""})
    random.shuffle(out)
    return out


def eligible(rating, no_ai):
    p = ["danbooru"]
    if rating == "general":
        p.append("safebooru")
    if not no_ai:
        p.append("nekosapi")
        if rating == "general":
            p.append("nekosbest")
    return p


class ScaleEffect(QGraphicsEffect):
    def __init__(self):
        super().__init__()
        self._scale = 1.0

    def getScale(self):
        return self._scale

    def setScale(self, v):
        self._scale = max(0.05, float(v))
        self.update()

    scale = Property(float, getScale, setScale)

    def draw(self, painter):
        res = self.sourcePixmap(Qt.LogicalCoordinates)
        if isinstance(res, tuple):
            pm, off = res
        else:
            pm, off = res, QPoint(0, 0)
        if pm is None or pm.isNull():
            return
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        w = pm.width() * self._scale
        h = pm.height() * self._scale
        x = off.x() + (pm.width() - w) / 2
        y = off.y() + (pm.height() - h) / 2
        painter.drawPixmap(QRectF(x, y, w, h), pm, QRectF(pm.rect()))


class KawaiiButton(QPushButton):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._effect = ScaleEffect()
        self.setGraphicsEffect(self._effect)
        self._anim = QPropertyAnimation(self._effect, b"scale")
        self._anim.setDuration(120)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def _toward(self, target):
        self._anim.stop()
        self._anim.setStartValue(self._effect.getScale())
        self._anim.setEndValue(target)
        self._anim.start()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._toward(0.90)
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._toward(1.0)
        super().mouseReleaseEvent(e)

    def leaveEvent(self, e):
        self._toward(1.0)
        super().leaveEvent(e)


class Fetcher:
    def __init__(self):
        self.q = queue.Queue()
        self.cache = {}
        self.lock = threading.Lock()

    def _fetch_any(self, prov, rating, no_ai):
        if prov == "danbooru":
            return fetch_danbooru(rating, [BASE_TAG], no_ai)
        if prov == "safebooru":
            return fetch_safebooru([BASE_TAG], no_ai)
        if prov == "nekosapi":
            return fetch_nekosapi(rating)
        if prov == "nekosbest":
            return fetch_nekosbest()
        return []

    def _pop_candidate(self, rating, no_ai):
        provs = eligible(rating, no_ai)
        random.shuffle(provs)
        for prov in provs:
            key = (prov, rating, no_ai)
            with self.lock:
                lst = self.cache.get(key)
                if lst:
                    return lst.pop()
            lst = self._fetch_any(prov, rating, no_ai)
            if lst:
                with self.lock:
                    cur = self.cache.get(key) or []
                    cur.extend(lst)
                    self.cache[key] = cur
                    return cur.pop()
        return None

    def fetch(self, rating, no_ai, gen):
        threading.Thread(target=self._run, args=(rating, no_ai, gen), daemon=True).start()

    def _run(self, rating, no_ai, gen):
        try:
            last = "нет результатов"
            for _ in range(30):
                p = self._pop_candidate(rating, no_ai)
                if not p:
                    last = "нет результатов ни в одном источнике"
                    time.sleep(0.3)
                    continue
                try:
                    data = http_get(p["url"], timeout=40)
                except Exception as e:
                    last = str(e)
                    continue
                q = dict(p)
                q["data"] = data
                self.q.put(("ok", gen, q))
                return
            raise RuntimeError(last)
        except Exception as e:
            self.q.put(("err", gen, str(e)))


class WaifuViewer(QMainWindow):
    def __init__(self, selftest=False):
        super().__init__()
        self.setWindowTitle("✿ Waifu Viewer ✿")
        if os.path.exists(LOGO):
            self.setWindowIcon(QIcon(LOGO))
        self.setStyleSheet(KAWAII_QSS)
        self.resize(980, 700)
        self.settings = QSettings("waifu-viewer", "waifu-viewer")
        self.fetcher = Fetcher()
        self.buffer = []
        self.inflight = 0
        self.gen = 0
        self.current = None
        self.pixmap = QPixmap()
        self.ack18 = False
        self.pending_next = False
        self.progress_at = time.time()
        self.selftest = selftest

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        hroot = QHBoxLayout(central)
        hroot.setContentsMargins(4, 4, 4, 4)
        hroot.setSpacing(4)

        left = QLabel(FLOWERS)
        left.setObjectName("sideFlowers")
        left.setAlignment(Qt.AlignCenter)
        left.setFixedWidth(26)
        hroot.addWidget(left)

        root = QVBoxLayout()
        root.setContentsMargins(4, 4, 4, 4)
        hroot.addLayout(root, 1)

        right = QLabel(FLOWERS)
        right.setObjectName("sideFlowers")
        right.setAlignment(Qt.AlignCenter)
        right.setFixedWidth(26)
        hroot.addWidget(right)

        bar = QHBoxLayout()
        if os.path.exists(LOGO):
            logo = QLabel()
            logo.setPixmap(QPixmap(LOGO).scaled(42, 42, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            logo.setFixedSize(46, 46)
            logo.setStyleSheet("background: transparent; border: none;")
            bar.addWidget(logo)
        bar.addWidget(QLabel("✿ Режим:"))
        self.mode = QComboBox()
        for label, _ in MODES:
            self.mode.addItem(label)
        self.mode.currentIndexChanged.connect(self.on_mode)
        bar.addWidget(self.mode)

        self.no_ai = QCheckBox("✿ Без ИИ (без нейросетей)")
        self.no_ai.setChecked(self.settings.value("no_ai", True, bool))
        self.no_ai.toggled.connect(self.on_noai)
        bar.addWidget(self.no_ai)

        self.btn_next = KawaiiButton("✿ Следующая")
        self.btn_next.setToolTip("Следующая (Space / →)")
        self.btn_next.clicked.connect(self.next_image)
        bar.addWidget(self.btn_next)
        self.btn_save = KawaiiButton("❀ Сохранить")
        self.btn_save.setToolTip("Сохранить (S)")
        self.btn_save.clicked.connect(self.save_current)
        bar.addWidget(self.btn_save)
        self.btn_src = KawaiiButton("✿ Источник")
        self.btn_src.setToolTip("Открыть источник (O)")
        self.btn_src.clicked.connect(self.open_source)
        bar.addWidget(self.btn_src)
        self.auto = QCheckBox("❀ Авто 5с")
        self.auto.toggled.connect(self._toggle_auto)
        bar.addWidget(self.auto)
        bar.addStretch(1)
        root.addLayout(bar)

        self.view = QLabel("Загрузка…")
        self.view.setObjectName("view")
        self.view.setAlignment(Qt.AlignCenter)
        self.view.setMinimumSize(320, 240)
        self.view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        root.addWidget(self.view, 1)

        self.setStatusBar(QStatusBar())
        self.auto_timer = QTimer(self)
        self.auto_timer.timeout.connect(self.next_image)
        QShortcut(QKeySequence(Qt.Key_Space), self, self.next_image)
        QShortcut(QKeySequence(Qt.Key_Right), self, self.next_image)
        QShortcut(QKeySequence("S"), self, self.save_current)
        QShortcut(QKeySequence("O"), self, self.open_source)

        self.poll = QTimer(self)
        self.poll.timeout.connect(self.drain)
        self.poll.start(120)
        self.watchdog = QTimer(self)
        self.watchdog.timeout.connect(self.check_stuck)
        self.watchdog.start(3000)

        if selftest:
            self.ack18 = True
        self.mode.setCurrentIndex(0)  # всегда старт SFW
        self.statusBar().showMessage("Готово")
        self.ensure_buffer()
        if selftest:
            QTimer.singleShot(900, self.next_image)
            QTimer.singleShot(16000, QApplication.quit)

    # ---- state ----
    def rating_for_fetch(self):
        key = MODES[self.mode.currentIndex()][1]
        if key == "general":
            return "general"
        if key == "explicit":
            return "explicit"
        return random.choice(["general", "explicit"])

    def on_mode(self, idx):
        label, key = MODES[idx]
        if key in ("mix", "explicit") and not self.ack18:
            r = QMessageBox.question(
                self, "Контент 18+",
                "Включаю режим для взрослых (18+).\nПодтверждаешь, что тебе есть 18?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if r != QMessageBox.Yes:
                self.mode.blockSignals(True)
                self.mode.setCurrentIndex(0)
                self.mode.blockSignals(False)
                self.statusBar().showMessage("Остался в режиме SFW")
                return
            self.ack18 = True
        self.reset_buffer()

    def on_noai(self, on):
        self.settings.setValue("no_ai", on)
        self.reset_buffer()

    def reset_buffer(self):
        self.buffer.clear()
        self.inflight = 0
        self.gen += 1
        self.pending_next = False
        self.progress_at = time.time()
        self.ensure_buffer()

    def ensure_buffer(self):
        while self.inflight < MAX_INFLIGHT and len(self.buffer) + self.inflight < TARGET_BUFFER:
            self.inflight += 1
            self.fetcher.fetch(self.rating_for_fetch(), self.no_ai.isChecked(), self.gen)

    def check_stuck(self):
        if self.inflight and not self.buffer and time.time() - self.progress_at > 40:
            self.inflight = 0
            self.gen += 1
            self.progress_at = time.time()
            self.statusBar().showMessage("Долго нет ответа — пробую снова…")
            self.ensure_buffer()

    def drain(self):
        got_ok = False
        while True:
            try:
                kind, gen, payload = self.fetcher.q.get_nowait()
            except queue.Empty:
                break
            if gen != self.gen:
                continue
            self.inflight = max(0, self.inflight - 1)
            self.progress_at = time.time()
            if kind == "ok":
                self.buffer.append(payload)
                got_ok = True
            else:
                self.statusBar().showMessage(f"Ошибка: {payload} — повторю")
        self.ensure_buffer()
        if got_ok and (self.current is None or self.pending_next):
            self.pending_next = False
            self.show_next()

    def show_next(self):
        if not self.buffer:
            self.pending_next = True
            self.statusBar().showMessage("Загрузка следующей… (перелистнётся сама)")
            self.ensure_buffer()
            return
        self.pending_next = False
        self.progress_at = time.time()
        item = self.buffer.pop(0)
        self.current = item
        pm = to_pixmap(item["data"])
        if pm.isNull():
            self.statusBar().showMessage("Битое изображение, дальше…")
            QTimer.singleShot(30, self.show_next)
            return
        self.pixmap = pm
        self.render()
        ai = "да" if item.get("is_ai") else "нет"
        self.statusBar().showMessage(
            f"[{item.get('origin','?')}]  {item.get('rating','?')}  •  "
            f"{item.get('artist') or '—'}  •  AI: {ai}  •  {pm.width()}×{pm.height()}")
        self.ensure_buffer()

    def next_image(self):
        self.show_next()

    def render(self):
        if self.pixmap.isNull():
            return
        self.view.setPixmap(self.pixmap.scaled(self.view.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.render()

    def save_current(self):
        if not self.current:
            return
        os.makedirs(SAVE_DIR, exist_ok=True)
        url = self.current["url"]
        ext = os.path.splitext(urllib.parse.urlparse(url).path)[1] or ".img"
        rating = self.current.get("rating", "img")
        origin = self.current.get("origin", "img").replace(".", "").replace(" ", "")
        path = os.path.join(SAVE_DIR, f"{datetime.now():%Y%m%d-%H%M%S}_{origin}_{rating}{ext}")
        try:
            with open(path, "wb") as f:
                f.write(self.current["data"])
            self.statusBar().showMessage(f"Сохранено: {path}")
        except Exception as e:
            self.statusBar().showMessage(f"Ошибка сохранения: {e}")

    def open_source(self):
        if not self.current:
            return
        url = self.current.get("source_url")
        if url:
            QDesktopServices.openUrl(QUrl(url))
        else:
            self.statusBar().showMessage("Нет ссылки на источник")

    def _toggle_auto(self, on):
        if on:
            self.auto_timer.start(5000)
        else:
            self.auto_timer.stop()


def main():
    selftest = os.environ.get("WAIFU_SELFTEST") == "1"
    app = QApplication(sys.argv)
    if os.path.exists(FONT_FILE):
        QFontDatabase.addApplicationFont(FONT_FILE)
    app.setApplicationName("Waifu Viewer")
    app.setFont(QFont("Varela Round", 10))
    if os.path.exists(LOGO):
        app.setWindowIcon(QIcon(LOGO))
    w = WaifuViewer(selftest=selftest)
    w.show()
    if selftest:
        def report():
            w.grab().save("/tmp/wv_grab.png")
            ok = w.current is not None
            print("SELFTEST current:", "yes" if ok else "no", file=sys.stderr)
            if ok:
                print("  origin:", w.current.get("origin"), "rating:", w.current.get("rating"),
                      "is_ai:", w.current.get("is_ai"), file=sys.stderr)
                print("  url:", w.current["url"][:90], file=sys.stderr)
        QTimer.singleShot(15000, report)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
