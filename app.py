"""
SuPerTTS (Qt) — Supertonic 3 기반 데스크톱 TTS 앱 (PySide6)

기능: 31개 언어, 화자 10종 + 커스텀 JSON, 속도/품질/무음, 감정 태그,
재생 타임라인(시크), 기록(History) 패널, 다크/라이트 테마, 앱 아이콘.
엔진: supertonic 인프로세스. 완전 로컬.

의존: pip install PySide6 supertonic
실행: python app.py
"""

import os
import sys
import json
import time
import shutil
import threading
from pathlib import Path

from PySide6.QtCore import Qt, QObject, Signal, QRunnable, QThreadPool, QUrl, QSettings
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QPalette
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtWidgets import (
    QApplication, QWidget, QMainWindow, QLabel, QPushButton, QComboBox,
    QSlider, QPlainTextEdit, QListWidget, QListWidgetItem, QLineEdit,
    QHBoxLayout, QVBoxLayout, QGridLayout, QFrame, QFileDialog, QMessageBox,
    QButtonGroup, QStackedWidget,
)

APP_NAME = "SuPerTTS"

# ---------------------------------------------------------------------------
# 카탈로그
# ---------------------------------------------------------------------------
LANGUAGES = [
    ("ko", "🇰🇷 한국어"), ("en", "🇺🇸 English"), ("ja", "🇯🇵 日本語"), ("ar", "🇸🇦 العربية"),
    ("bg", "🇧🇬 Български"), ("cs", "🇨🇿 Čeština"), ("da", "🇩🇰 Dansk"), ("de", "🇩🇪 Deutsch"),
    ("el", "🇬🇷 Ελληνικά"), ("es", "🇪🇸 Español"), ("et", "🇪🇪 Eesti"), ("fi", "🇫🇮 Suomi"),
    ("fr", "🇫🇷 Français"), ("hi", "🇮🇳 हिन्दी"), ("hr", "🇭🇷 Hrvatski"), ("hu", "🇭🇺 Magyar"),
    ("id", "🇮🇩 Indonesia"), ("it", "🇮🇹 Italiano"), ("lt", "🇱🇹 Lietuvių"), ("lv", "🇱🇻 Latviešu"),
    ("nl", "🇳🇱 Nederlands"), ("pl", "🇵🇱 Polski"), ("pt", "🇵🇹 Português"), ("ro", "🇷🇴 Română"),
    ("ru", "🇷🇺 Русский"), ("sk", "🇸🇰 Slovenčina"), ("sl", "🇸🇮 Slovenščina"), ("sv", "🇸🇪 Svenska"),
    ("tr", "🇹🇷 Türkçe"), ("uk", "🇺🇦 Українська"), ("vi", "🇻🇳 Tiếng Việt"), ("na", "🌐 자동 감지"),
]
LANG_LABEL = {code: label for code, label in LANGUAGES}

PRESET_VOICES = [
    ("M1", "Alex", "male", "차분하고 명확한 아나운서 톤", "🧑‍💼"),
    ("M2", "Daniel", "male", "깊고 안정적인 내레이션", "🧔"),
    ("M3", "Leo", "male", "젊고 활기찬 진행자", "👨"),
    ("M4", "Noah", "male", "따뜻하고 신뢰감 있는 톤", "👴"),
    ("M5", "Kai", "male", "경쾌하고 캐주얼한 목소리", "🧑"),
    ("F1", "Sarah", "female", "명랑하고 밝은 캐릭터", "👩‍💼"),
    ("F2", "Mina", "female", "부드럽고 친근한 상담 톤", "👩"),
    ("F3", "Yuna", "female", "또렷하고 전문적인 뉴스 앵커", "👩‍🦰"),
    ("F4", "Hana", "female", "차분하고 우아한 내레이션", "👱‍♀️"),
    ("F5", "Rin", "female", "발랄하고 젊은 캐릭터", "👧"),
]
PRESET_IDS = {v[0] for v in PRESET_VOICES}

EMOTION_TAGS = [("😄 웃음", "<laugh>"), ("💨 숨소리", "<breath>"),
                ("😮‍💨 한숨", "<sigh>"), ("😱 비명", "<scream>")]
QUALITY = [("빠름", 2), ("보통", 5), ("고품질", 10)]

CONFIG_DIR = Path.home() / ".supertts_xplat"
VOICES_DIR = CONFIG_DIR / "voices"
HISTORY_DIR = CONFIG_DIR / "history"
HISTORY_JSON = CONFIG_DIR / "history.json"
HISTORY_MAX = 50


# ---------------------------------------------------------------------------
# 테마 (라이트/다크 QSS)
# ---------------------------------------------------------------------------
def build_qss(dark: bool) -> str:
    if dark:
        c = dict(bg="#1e1f22", panel="#2a2c30", border="#3a3d42", text="#e8e9ea",
                 sub="#9aa0a6", input="#34373c", sel="#16365f", seltext="#cfe0ff",
                 tag="#34373c", taghover="#3f434a", btnhover="#34373c")
    else:
        c = dict(bg="#f5f6f8", panel="#ffffff", border="#e3e5e8", text="#1c1c1e",
                 sub="#6b7178", input="#f0f1f3", sel="#e7f0ff", seltext="#0a3d91",
                 tag="#eef1f5", taghover="#e0e5ec", btnhover="#eef1f5")
    accent = "#0a84ff"
    return f"""
* {{ font-family: 'Segoe UI','Apple SD Gothic Neo','Malgun Gothic',sans-serif; font-size: 13px; }}
QMainWindow, QWidget {{ background: {c['bg']}; color: {c['text']}; }}
#Sidebar {{ background: {c['panel']}; border-right: 1px solid {c['border']}; }}
#OptionBar, #ControlBar {{ background: {c['panel']}; border: 1px solid {c['border']}; border-radius: 10px; }}
QLabel#Title {{ font-size: 15px; font-weight: 600; }}
QLabel#Caption, #StatusBar {{ color: {c['sub']}; font-size: 11px; }}
QPlainTextEdit {{ background: {c['panel']}; border: 1px solid {c['border']}; border-radius: 10px; padding: 10px; font-size: 14px; color: {c['text']}; }}
QLineEdit {{ background: {c['input']}; border: 1px solid {c['border']}; border-radius: 8px; padding: 6px 8px; color: {c['text']}; }}
QComboBox {{ background: {c['panel']}; border: 1px solid {c['border']}; border-radius: 8px; padding: 5px 8px; min-height: 22px; color: {c['text']}; }}
QComboBox QAbstractItemView {{ background: {c['panel']}; color: {c['text']}; selection-background-color: {c['sel']}; selection-color: {c['seltext']}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QPushButton {{ background: {c['panel']}; border: 1px solid {c['border']}; border-radius: 8px; padding: 7px 12px; color: {c['text']}; }}
QPushButton:hover {{ background: {c['btnhover']}; }}
QPushButton:checked {{ background: {c['sel']}; color: {c['seltext']}; border-color: {accent}; }}
QPushButton:disabled {{ color: {c['sub']}; }}
QPushButton#Primary {{ background: {accent}; color: white; border: none; font-weight: 600; padding: 9px 18px; }}
QPushButton#Primary:hover {{ background: #0070e0; }}
QPushButton#Primary:disabled {{ background: #6aa9e8; }}
QPushButton#Tag {{ padding: 5px 10px; border-radius: 14px; background: {c['tag']}; border: none; }}
QPushButton#Tag:hover {{ background: {c['taghover']}; }}
QPushButton#Icon {{ border-radius: 16px; padding: 6px 10px; }}
QListWidget {{ background: {c['panel']}; border: none; color: {c['text']}; }}
QListWidget::item {{ border-radius: 8px; padding: 4px; margin: 2px 6px; }}
QListWidget::item:selected {{ background: {c['sel']}; color: {c['seltext']}; }}
QSlider::groove:horizontal {{ height: 4px; background: {c['border']}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {accent}; width: 14px; height: 14px; margin: -6px 0; border-radius: 7px; }}
"""


def detect_dark(app) -> bool:
    try:
        from PySide6.QtCore import Qt as _Qt
        scheme = app.styleHints().colorScheme()
        return scheme == _Qt.ColorScheme.Dark
    except Exception:
        return app.palette().color(QPalette.Window).lightness() < 128


def make_icon_pixmap(size: int = 256) -> QPixmap:
    """둥근 사각형 + 웨이브폼 막대로 앱 아이콘을 그린다(파일 불필요)."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#0a84ff"))
    m = size * 0.0625
    p.drawRoundedRect(m, m, size - 2 * m, size - 2 * m, size * 0.19, size * 0.19)
    p.setPen(QPen(QColor("white"), size * 0.055, Qt.SolidLine, Qt.RoundCap))
    cx, cy = size / 2, size / 2
    heights = [0.16, 0.34, 0.50, 0.34, 0.16]
    for i, h in enumerate(heights):
        x = cx + (i - 2) * size * 0.155
        half = size * h
        p.drawLine(int(x), int(cy - half), int(x), int(cy + half))
    p.end()
    return pm


def fmt_ms(ms: int) -> str:
    s = max(0, ms) // 1000
    return f"{s // 60:02d}:{s % 60:02d}"


# ---------------------------------------------------------------------------
# 엔진
# ---------------------------------------------------------------------------
class TTSEngine:
    def __init__(self):
        self.tts = None
        self._lock = threading.Lock()

    def ensure_loaded(self):
        with self._lock:
            if self.tts is not None:
                return
            try:
                from supertonic import TTS
            except ImportError as e:
                raise RuntimeError("supertonic 패키지가 없습니다. 'pip install supertonic' 후 다시 실행하세요.") from e
            self.tts = TTS(auto_download=True)

    def style_for(self, voice_id):
        if voice_id in PRESET_IDS:
            return self.tts.get_voice_style(voice_name=voice_id)
        path = VOICES_DIR / f"{voice_id}.json"
        if not path.exists():
            raise RuntimeError(f"커스텀 보이스 파일 없음: {path}")
        if not hasattr(self.tts, "get_voice_style_from_path"):
            raise RuntimeError("설치된 SDK가 커스텀 스타일 로딩을 지원하지 않습니다.")
        return self.tts.get_voice_style_from_path(path)

    def synthesize(self, text, voice_id, lang, steps, speed, silence, out_path):
        self.ensure_loaded()
        style = self.style_for(voice_id)
        kwargs = dict(voice_style=style, lang=lang, total_steps=steps, speed=speed, silence_duration=silence)
        wav = None
        while True:
            try:
                wav, _ = self.tts.synthesize(text, **kwargs)
                break
            except TypeError as e:
                removed = None
                for k in ("silence_duration", "total_steps", "speed"):
                    if k in kwargs and k in str(e):
                        del kwargs[k]
                        removed = k
                        break
                if removed is None:
                    raise
        self.tts.save_audio(wav, out_path)
        return out_path


class WorkerSignals(QObject):
    finished = Signal(str, dict)
    failed = Signal(str)


class SynthWorker(QRunnable):
    def __init__(self, engine, params, out_path, meta):
        super().__init__()
        self.engine, self.params, self.out_path, self.meta = engine, params, out_path, meta
        self.signals = WorkerSignals()

    def run(self):
        try:
            self.engine.synthesize(out_path=self.out_path, **self.params)
            self.signals.finished.emit(self.out_path, self.meta)
        except Exception as e:
            self.signals.failed.emit(str(e))


# ---------------------------------------------------------------------------
# 커스텀 보이스 / 기록 저장
# ---------------------------------------------------------------------------
def list_custom_voices():
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(p.stem for p in VOICES_DIR.glob("*.json"))


def import_voice_json(src_path, name):
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    with open(src_path, "r", encoding="utf-8") as f:
        obj = json.load(f)
    if "style_ttl" not in obj:
        raise ValueError("유효한 보이스 스타일이 아닙니다 (style_ttl 누락).")
    slug = "".join(ch if ch.isalnum() else "_" for ch in name).strip("_") or "voice"
    if slug.upper() in PRESET_IDS:
        slug = "my_" + slug
    with open(VOICES_DIR / f"{slug}.json", "w", encoding="utf-8") as f:
        json.dump(obj, f)
    return slug


def load_history():
    if HISTORY_JSON.exists():
        try:
            return json.loads(HISTORY_JSON.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def save_history(items):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_JSON.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# 메인 윈도우
# ---------------------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — Qt")
        self.resize(960, 660)
        self.setMinimumSize(840, 580)

        self.settings = QSettings("SuPerTTS", "Qt")
        self.dark = self.settings.value("dark", detect_dark(QApplication.instance()), type=bool)
        self.engine = TTSEngine()
        self.pool = QThreadPool.globalInstance()
        self.last_wav = None
        self.selected_voice = self.settings.value("voice", "M1", type=str)
        self.history = load_history()
        self._seeking = False

        self.audio_out = QAudioOutput()
        self.player = QMediaPlayer()
        self.player.setAudioOutput(self.audio_out)
        self.player.positionChanged.connect(self._on_position)
        self.player.durationChanged.connect(self._on_duration)
        self.player.playbackStateChanged.connect(self._on_playstate)

        self._build()
        self._apply_theme()
        self._refresh_voices()
        self._refresh_history()

    # ----- 레이아웃 -----
    def _build(self):
        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._sidebar(), 0)
        root.addWidget(self._main_pane(), 1)
        self.setCentralWidget(central)

    def _sidebar(self):
        w = QFrame()
        w.setObjectName("Sidebar")
        w.setFixedWidth(290)
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 14, 12, 12)
        lay.setSpacing(8)

        # 화자 / 기록 전환
        switch = QHBoxLayout()
        self.tab_group = QButtonGroup(self)
        self.btn_voices = QPushButton("화자")
        self.btn_history = QPushButton("기록")
        for i, b in enumerate((self.btn_voices, self.btn_history)):
            b.setCheckable(True)
            self.tab_group.addButton(b, i)
            switch.addWidget(b)
        self.btn_voices.setChecked(True)
        self.tab_group.idClicked.connect(lambda i: self.stack.setCurrentIndex(i))
        lay.addLayout(switch)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._voices_page())
        self.stack.addWidget(self._history_page())
        lay.addWidget(self.stack, 1)
        return w

    def _voices_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        self.search = QLineEdit()
        self.search.setPlaceholderText("화자 검색")
        self.search.textChanged.connect(self._refresh_voices)
        lay.addWidget(self.search)

        fbar = QHBoxLayout()
        self.filter_group = QButtonGroup(self)
        for i, label in enumerate(["전체", "남성", "여성"]):
            b = QPushButton(label)
            b.setCheckable(True)
            if i == 0:
                b.setChecked(True)
            b.clicked.connect(self._refresh_voices)
            self.filter_group.addButton(b, i)
            fbar.addWidget(b)
        lay.addLayout(fbar)

        self.voice_list = QListWidget()
        self.voice_list.itemClicked.connect(self._on_voice_clicked)
        lay.addWidget(self.voice_list, 1)

        imp = QPushButton("＋ 보이스 JSON 가져오기")
        imp.clicked.connect(self.on_import_voice)
        lay.addWidget(imp)
        return page

    def _history_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        self.history_list = QListWidget()
        self.history_list.itemClicked.connect(self._on_history_clicked)
        lay.addWidget(self.history_list, 1)

        row = QHBoxLayout()
        save_btn = QPushButton("선택 WAV 저장")
        save_btn.clicked.connect(self._save_selected_history)
        clear_btn = QPushButton("기록 비우기")
        clear_btn.clicked.connect(self._clear_history)
        row.addWidget(save_btn)
        row.addWidget(clear_btn)
        lay.addLayout(row)
        return page

    def _main_pane(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        opt = QFrame()
        opt.setObjectName("OptionBar")
        g = QGridLayout(opt)
        g.setContentsMargins(12, 10, 12, 10)
        g.setHorizontalSpacing(12)

        g.addWidget(QLabel("언어"), 0, 0)
        self.lang_combo = QComboBox()
        for _, label in LANGUAGES:
            self.lang_combo.addItem(label)
        g.addWidget(self.lang_combo, 0, 1)

        g.addWidget(QLabel("품질"), 0, 2)
        self.quality_combo = QComboBox()
        for name, _ in QUALITY:
            self.quality_combo.addItem(name)
        self.quality_combo.setCurrentIndex(1)
        g.addWidget(self.quality_combo, 0, 3)

        # 테마 토글
        self.theme_btn = QPushButton()
        self.theme_btn.setObjectName("Icon")
        self.theme_btn.clicked.connect(self._toggle_theme)
        g.addWidget(self.theme_btn, 0, 5)

        g.addWidget(QLabel("속도"), 1, 0)
        self.speed = QSlider(Qt.Horizontal)
        self.speed.setRange(50, 200)
        self.speed.setValue(100)
        self.speed_lbl = QLabel("1.00×")
        self.speed.valueChanged.connect(lambda v: self.speed_lbl.setText(f"{v/100:.2f}×"))
        g.addWidget(self.speed, 1, 1)
        g.addWidget(self.speed_lbl, 1, 2)

        g.addWidget(QLabel("무음"), 1, 3)
        self.silence = QSlider(Qt.Horizontal)
        self.silence.setRange(0, 100)
        self.silence.setValue(30)
        self.silence_lbl = QLabel("0.30s")
        self.silence.valueChanged.connect(lambda v: self.silence_lbl.setText(f"{v/100:.2f}s"))
        g.addWidget(self.silence, 1, 4)
        g.addWidget(self.silence_lbl, 1, 5)
        lay.addWidget(opt)

        tagbar = QHBoxLayout()
        tagbar.addWidget(QLabel("감정 태그"))
        for label, tag in EMOTION_TAGS:
            b = QPushButton(label)
            b.setObjectName("Tag")
            b.clicked.connect(lambda _=False, t=tag: self.editor.insertPlainText(t))
            tagbar.addWidget(b)
        tagbar.addStretch(1)
        lay.addLayout(tagbar)

        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("읽어 줄 텍스트를 입력하세요…")
        lay.addWidget(self.editor, 1)

        # 컨트롤 바 (타임라인 + 버튼)
        ctrl = QFrame()
        ctrl.setObjectName("ControlBar")
        cv = QVBoxLayout(ctrl)
        cv.setContentsMargins(12, 8, 12, 8)
        cv.setSpacing(6)

        timeline = QHBoxLayout()
        self.cur_lbl = QLabel("00:00")
        self.seek = QSlider(Qt.Horizontal)
        self.seek.setRange(0, 0)
        self.seek.sliderPressed.connect(lambda: setattr(self, "_seeking", True))
        self.seek.sliderReleased.connect(self._seek_release)
        self.total_lbl = QLabel("00:00")
        timeline.addWidget(self.cur_lbl)
        timeline.addWidget(self.seek, 1)
        timeline.addWidget(self.total_lbl)
        cv.addLayout(timeline)

        btns = QHBoxLayout()
        self.synth_btn = QPushButton("음성 생성")
        self.synth_btn.setObjectName("Primary")
        self.synth_btn.clicked.connect(self.on_synthesize)
        btns.addWidget(self.synth_btn)
        btns.addStretch(1)
        self.play_btn = QPushButton("▶ 재생")
        self.play_btn.setEnabled(False)
        self.play_btn.clicked.connect(self.on_play_pause)
        btns.addWidget(self.play_btn)
        self.stop_btn = QPushButton("■ 정지")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.on_stop)
        btns.addWidget(self.stop_btn)
        self.save_btn = QPushButton("⬇ WAV 저장")
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self.on_save)
        btns.addWidget(self.save_btn)
        cv.addLayout(btns)
        lay.addWidget(ctrl)

        self.status = QLabel("준비됨. 첫 합성 시 모델을 불러옵니다(수십 초 소요 가능).")
        self.status.setObjectName("StatusBar")
        lay.addWidget(self.status)
        return w

    # ----- 테마 -----
    def _apply_theme(self):
        self.setStyleSheet(build_qss(self.dark))
        self.theme_btn.setText("☀️" if self.dark else "🌙")

    def _toggle_theme(self):
        self.dark = not self.dark
        self.settings.setValue("dark", self.dark)
        self._apply_theme()

    # ----- 화자 -----
    def _refresh_voices(self):
        self.voice_list.clear()
        q = self.search.text().strip().lower()
        fid = self.filter_group.checkedId()

        def add(vid, name, desc, thumb, custom=False):
            it = QListWidgetItem(f"{thumb}  {name}" + ("  ·커스텀" if custom else "") + f"\n      {desc}")
            it.setData(Qt.UserRole, vid)
            self.voice_list.addItem(it)
            if vid == self.selected_voice:
                self.voice_list.setCurrentItem(it)

        for cid in list_custom_voices():
            if fid in (1, 2):
                continue
            if q and q not in cid.lower():
                continue
            add(cid, cid, "가져온 커스텀 보이스", "🎙️", custom=True)

        for vid, name, gender, desc, thumb in PRESET_VOICES:
            if fid == 1 and gender != "male":
                continue
            if fid == 2 and gender != "female":
                continue
            if q and q not in name.lower() and q not in desc.lower():
                continue
            add(vid, name, desc, thumb)

    def _on_voice_clicked(self, item):
        self.selected_voice = item.data(Qt.UserRole)
        self.settings.setValue("voice", self.selected_voice)
        self.status.setText(f"화자 선택: {self.selected_voice}")

    def on_import_voice(self):
        path, _ = QFileDialog.getOpenFileName(self, "스타일 JSON 선택", "", "JSON (*.json)")
        if not path:
            return
        name = os.path.splitext(os.path.basename(path))[0]
        try:
            slug = import_voice_json(path, name)
        except Exception as e:
            QMessageBox.critical(self, "가져오기 실패", str(e))
            return
        self.selected_voice = slug
        self._refresh_voices()
        self.status.setText(f"커스텀 보이스 '{slug}' 추가됨.")

    # ----- 기록 -----
    def _refresh_history(self):
        self.history_list.clear()
        for h in self.history:
            snippet = (h.get("text", "")[:40]).replace("\n", " ")
            lang_lbl = LANG_LABEL.get(h.get("lang", ""), h.get("lang", ""))
            t = time.strftime("%m-%d %H:%M", time.localtime(h.get("ts", 0)))
            it = QListWidgetItem(f"{snippet}\n      {h.get('voice','')} · {lang_lbl} · {t}")
            it.setData(Qt.UserRole, h.get("path"))
            self.history_list.addItem(it)

    def _add_history(self, path, meta):
        entry = {"text": meta["text"], "voice": meta["voice"], "lang": meta["lang"],
                 "path": path, "ts": time.time()}
        self.history.insert(0, entry)
        # 초과분 파일 정리
        for old in self.history[HISTORY_MAX:]:
            try:
                p = old.get("path")
                if p and os.path.exists(p):
                    os.remove(p)
            except OSError:
                pass
        self.history = self.history[:HISTORY_MAX]
        save_history(self.history)
        self._refresh_history()

    def _on_history_clicked(self, item):
        path = item.data(Qt.UserRole)
        if path and os.path.exists(path):
            self.last_wav = path
            self.play_btn.setEnabled(True)
            self.save_btn.setEnabled(True)
            self._play(path)
        else:
            self.status.setText("오디오 파일을 찾을 수 없습니다(삭제됨).")

    def _save_selected_history(self):
        item = self.history_list.currentItem()
        if not item:
            return
        path = item.data(Qt.UserRole)
        if path and os.path.exists(path):
            self.last_wav = path
            self.on_save()

    def _clear_history(self):
        if QMessageBox.question(self, "기록 비우기", "모든 기록을 삭제할까요?") != QMessageBox.Yes:
            return
        for h in self.history:
            try:
                p = h.get("path")
                if p and os.path.exists(p):
                    os.remove(p)
            except OSError:
                pass
        self.history = []
        save_history(self.history)
        self._refresh_history()

    # ----- 합성 -----
    def _lang_code(self):
        return LANGUAGES[self.lang_combo.currentIndex()][0]

    def _steps(self):
        return QUALITY[self.quality_combo.currentIndex()][1]

    def on_synthesize(self):
        text = self.editor.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, APP_NAME, "텍스트를 입력하세요.")
            return
        lang = self._lang_code()
        params = dict(text=text, voice_id=self.selected_voice, lang=lang,
                      steps=self._steps(), speed=round(self.speed.value() / 100, 2),
                      silence=round(self.silence.value() / 100, 2))
        meta = {"text": text, "voice": self.selected_voice, "lang": lang}
        HISTORY_DIR.mkdir(parents=True, exist_ok=True)
        out = str(HISTORY_DIR / f"{int(time.time()*1000)}.wav")

        self.synth_btn.setEnabled(False)
        self.synth_btn.setText("합성 중…")
        self.status.setText("합성 중…")

        worker = SynthWorker(self.engine, params, out, meta)
        worker.signals.finished.connect(self._on_done)
        worker.signals.failed.connect(self._on_fail)
        self.pool.start(worker)

    def _on_done(self, path, meta):
        self.last_wav = path
        self.synth_btn.setEnabled(True)
        self.synth_btn.setText("음성 생성")
        self.play_btn.setEnabled(True)
        self.save_btn.setEnabled(True)
        self._add_history(path, meta)
        self.status.setText("완료. 자동 재생합니다.")
        self._play(path)

    def _on_fail(self, msg):
        self.synth_btn.setEnabled(True)
        self.synth_btn.setText("음성 생성")
        self.status.setText(f"실패: {msg}")
        QMessageBox.critical(self, "음성 생성 실패", msg)

    # ----- 재생/타임라인 -----
    def _play(self, path):
        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.play()
        self.stop_btn.setEnabled(True)

    def on_play_pause(self):
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            if self.player.source().isEmpty() and self.last_wav:
                self.player.setSource(QUrl.fromLocalFile(self.last_wav))
            self.player.play()
            self.stop_btn.setEnabled(True)

    def on_stop(self):
        self.player.stop()
        self.status.setText("정지됨.")

    def _on_position(self, ms):
        if not self._seeking:
            self.seek.setValue(ms)
        self.cur_lbl.setText(fmt_ms(ms))

    def _on_duration(self, ms):
        self.seek.setRange(0, ms)
        self.total_lbl.setText(fmt_ms(ms))

    def _seek_release(self):
        self.player.setPosition(self.seek.value())
        self._seeking = False

    def _on_playstate(self, state):
        if state == QMediaPlayer.PlayingState:
            self.play_btn.setText("⏸ 일시정지")
        else:
            self.play_btn.setText("▶ 재생")

    def on_save(self):
        if not self.last_wav:
            return
        dest, _ = QFileDialog.getSaveFileName(self, "WAV 저장", "SuPerTTS.wav", "WAV (*.wav)")
        if not dest:
            return
        try:
            shutil.copyfile(self.last_wav, dest)
            self.status.setText(f"저장됨: {dest}")
        except Exception as e:
            QMessageBox.critical(self, "저장 오류", str(e))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(QIcon(make_icon_pixmap()))
    win = MainWindow()
    win.setWindowIcon(QIcon(make_icon_pixmap()))
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
