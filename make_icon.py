"""
앱 아이콘(.ico)을 생성한다. Windows 실행파일(PyInstaller --icon)용.
GitHub Actions Windows 러너에서 실행됨. (헤드리스 환경에서 동작하도록 offscreen 사용)
"""
import os, sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QPixmap, QPainter, QColor, QPen


def make_pixmap(size: int = 256) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#0a84ff"))
    m = size * 0.0625
    p.drawRoundedRect(m, m, size - 2 * m, size - 2 * m, size * 0.19, size * 0.19)
    p.setPen(QPen(QColor("white"), size * 0.055, Qt.SolidLine, Qt.RoundCap))
    cx = cy = size / 2
    heights = [0.16, 0.34, 0.50, 0.34, 0.16]
    for i, h in enumerate(heights):
        x = cx + (i - 2) * size * 0.155
        half = size * h
        p.drawLine(int(x), int(cy - half), int(x), int(cy + half))
    p.end()
    return pm


def main():
    app = QGuiApplication(sys.argv)  # noqa: F841 — QPixmap 사용 위해 필요
    pm = make_pixmap(256)
    ok = pm.save("icon.ico", "ICO")
    if not ok:
        # 일부 Qt 빌드에서 ico 미지원이면 PNG 폴백 후 stderr 안내
        pm.save("icon.png", "PNG")
        print("WARNING: icon.ico 저장 실패 → icon.png 만 생성됨", file=sys.stderr)
        sys.exit(1)
    print("OK: icon.ico generated")


if __name__ == "__main__":
    main()
