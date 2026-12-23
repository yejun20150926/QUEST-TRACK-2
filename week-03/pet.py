"""모래벌레 데스크톱 펫. 화면 오른쪽 아래에 떠 있는다."""
import math
import sys
import time
from collections import deque
from pathlib import Path

from pynput import keyboard
from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QCursor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QPushButton, QWidget

HERE = Path(__file__).parent
ART = HERE / "art"
# .exe 로 켰을 때는 .exe 옆에, 아니면 pet.py 옆에 최고 기록을 둔다.
BEST_FILE = (
    Path(sys.executable).parent if getattr(sys, "frozen", False) else HERE
) / "best.txt"
PET_SIZE = 200  # 펫 크기(픽셀)
TOP_SPACE = 6  # 숨 쉴 때 머리가 잘리지 않게 남겨 두는 자리
TEXT_HEIGHT = 26  # 타수를 보여 주는 자리
POSE_MS = 150  # 한 번 칠 때 누르고 있는 시간(0.001초)
SLEEP_AFTER = 60  # 이만큼(초) 안 치면 잠든다
BREATH_SECONDS = 3  # 숨 한 번 쉬는 시간
BREATH_SIZE = 4  # 숨 쉴 때 위로 늘어나는 크기(픽셀)
# 쉬는 그림에서 얼굴이 있는 곳(그림 전체를 1로 볼 때)
FACE_X, FACE_Y = 0.498, 0.343
FACE_W, FACE_H = 0.31, 0.29  # 얼굴과 둘레 살의 반지름
FACE_MOVE = 13  # 얼굴이 마우스 쪽으로 움직이는 가장 먼 거리(픽셀)
LOOK_FAR = 250  # 마우스가 이만큼 떨어지면 끝까지 돌아본다
WINDOW = 5  # 최근 몇 초로 타수를 셀지


class KeyCounter(QObject):
    """키를 한 번 칠 때마다 "쳤다"고만 알린다. 어떤 키인지는 보지 않는다."""

    typed = Signal()

    def __init__(self):
        super().__init__()
        # 꾹 누르면 "눌렀다"는 여러 번 오지만 "뗐다"는 한 번만 온다.
        self.listener = keyboard.Listener(on_release=self.on_release)

    def start(self):
        self.listener.start()

    def stop(self):
        self.listener.stop()

    def on_release(self, _key):
        # _key 는 pynput 이 꼭 넘겨주는 값이라 받기만 하고 쓰지 않는다.
        self.typed.emit()


class Speed:
    """친 시각만 가지고 1분에 몇 타인지 계산한다."""

    def __init__(self, best=0):
        self.best = best
        self.times = deque()

    def add(self, now):
        self.times.append(now)
        self.best = max(self.best, self.current(now))

    def reset(self):
        self.best = 0
        self.times.clear()

    def current(self, now):
        while self.times and now - self.times[0] >= WINDOW:
            self.times.popleft()
        return len(self.times) * 60 // WINDOW


def load_best():
    try:
        return max(0, int(BEST_FILE.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return 0  # 파일이 없거나 숫자가 아니면 0부터


def save_best(best):
    try:
        BEST_FILE.write_text(str(best), encoding="utf-8")
    except OSError:
        pass  # 저장하지 못해도 펫은 계속 움직인다


class Pet(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("모래벌레 펫")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool  # 작업 표시줄에는 나오지 않는다
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(PET_SIZE, TOP_SPACE + PET_SIZE + TEXT_HEIGHT)

        self.pictures = {
            name: self.load(name) for name in ("idle", "left", "right", "sleep")
        }
        self.pose = "idle"
        self.next_side = "left"
        self.drag_from = None

        self.add_close_button()

        self.saved_best = load_best()
        self.speed = Speed(self.saved_best)
        self.show_best = True
        self.text = ""
        self.refresh_text()
        self.text_timer = QTimer(self, interval=250)
        self.text_timer.timeout.connect(self.refresh_text)
        self.text_timer.start()

        self.last_typed = time.monotonic()
        self.look = QPointF(0, 0)  # 얼굴이 보는 쪽, -1 ~ 1
        self.breath_timer = QTimer(self, interval=33)
        self.breath_timer.timeout.connect(self.breathe)
        self.breath_timer.start()

        self.rest_timer = QTimer(self, singleShot=True, interval=POSE_MS)
        self.rest_timer.timeout.connect(lambda: self.set_pose("idle"))
        self.move_to_corner()

    def load(self, name):
        picture = QPixmap(str(ART / f"{name}.png"))
        if picture.isNull():
            raise FileNotFoundError(f"그림을 찾을 수 없어: {name}.png")
        ratio = self.devicePixelRatioF()
        side = round(PET_SIZE * ratio)
        picture = picture.scaled(
            side, side, mode=Qt.TransformationMode.SmoothTransformation
        )
        picture.setDevicePixelRatio(ratio)
        return picture

    def add_close_button(self):
        button = QPushButton("×", self)
        button.setGeometry(PET_SIZE - 28, 4, 24, 24)
        button.setToolTip("펫 끄기")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setStyleSheet(
            "QPushButton { background: #3a2416; color: white; border: none;"
            " border-radius: 12px; font-size: 17px; font-weight: bold;"
            " padding: 0 0 2px 0; }"
            "QPushButton:hover { background: #d42a2a; }"
        )
        button.clicked.connect(QApplication.quit)
        self.close_button = button

    def move_to_corner(self):
        # availableGeometry 는 작업 표시줄을 뺀 화면이다.
        area = QApplication.primaryScreen().availableGeometry()
        self.move(
            area.right() + 1 - self.width(), area.bottom() + 1 - self.height()
        )

    def set_pose(self, pose):
        self.pose = pose
        self.update()

    def refresh_text(self):
        now_speed = self.speed.current(time.monotonic())
        text = f"{now_speed}타"
        if self.show_best:
            text += f" · 최고 {self.speed.best}타"
        if text != self.text:
            self.text = text
            self.update()
        # 치는 동안에는 기다렸다가, 멈추면 최고 기록을 한 번만 저장한다.
        if now_speed == 0:
            self.save()

    def reset_best(self):
        self.speed.reset()
        self.refresh_text()

    def set_show_best(self, show):
        self.show_best = show
        self.refresh_text()

    def save(self):
        if self.speed.best != self.saved_best:
            self.saved_best = self.speed.best
            save_best(self.saved_best)

    def breathe(self):
        if self.pose in ("left", "right"):
            return
        if time.monotonic() - self.last_typed >= SLEEP_AFTER:
            self.pose = "sleep"
        self.follow_mouse()
        self.update()

    def follow_mouse(self):
        # 마우스가 있는 자리만 잠깐 보고, 저장하지 않는다.
        face = QPointF(self.pos()) + QPointF(
            FACE_X * PET_SIZE, TOP_SPACE + FACE_Y * PET_SIZE
        )
        way = QPointF(QCursor.pos()) - face
        far = math.hypot(way.x(), way.y())
        target = way / max(far, LOOK_FAR)
        # 한 번에 돌지 않고 조금씩 따라가서 부드럽게 보인다.
        self.look += (target - self.look) * 0.25

    def draw_face(self, painter, picture, place):
        """얼굴을 겹겹이 그린다. 안쪽일수록 더 많이 밀어서 틈이 안 생긴다."""
        source = QRectF(picture.rect())
        steps = 16
        for i in range(1, steps + 1):
            size = 1 - 0.75 * i / steps  # 둘레 살에서 목구멍까지
            # 둘레에서 빠르게, 안쪽에서는 천천히 더 밀린다.
            push = FACE_MOVE * (1 - size**2)
            shift = QPointF(self.look.x() * push, self.look.y() * push * 0.8)
            center = shift + QPointF(
                place.x() + FACE_X * place.width(),
                place.y() + FACE_Y * place.height(),
            )
            ring = QPainterPath()
            ring.addEllipse(
                center, FACE_W * PET_SIZE * size, FACE_H * PET_SIZE * size
            )
            painter.save()
            painter.setClipPath(ring)
            painter.drawPixmap(place.translated(shift), picture, source)
            painter.restore()

    def breath_height(self):
        if self.pose in ("left", "right"):
            return 0
        resting = time.monotonic() - self.last_typed
        wave = 1 - math.cos(2 * math.pi * resting / BREATH_SECONDS)
        return BREATH_SIZE * wave / 2

    def on_typed(self):
        self.last_typed = time.monotonic()
        self.speed.add(self.last_typed)
        self.refresh_text()
        self.set_pose(self.next_side)
        self.next_side = "right" if self.next_side == "left" else "left"
        self.rest_timer.start()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        picture = self.pictures[self.pose]
        # 바닥은 그대로 두고 위로만 살짝 늘려서 숨 쉬는 것처럼 보이게 한다.
        breath = self.breath_height()
        place = QRectF(0, TOP_SPACE - breath, PET_SIZE, PET_SIZE + breath)
        painter.drawPixmap(place, picture, QRectF(picture.rect()))
        if self.pose == "idle":
            self.draw_face(painter, picture, place)
        self.draw_text(painter)

    def draw_text(self, painter):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = painter.font()
        font.setPixelSize(14)
        font.setBold(True)
        painter.setFont(font)
        width = painter.fontMetrics().horizontalAdvance(self.text) + 20
        box = QRectF(
            (self.width() - width) / 2,
            self.height() - TEXT_HEIGHT + 2,
            width,
            TEXT_HEIGHT - 4,
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(58, 36, 22, 230))
        painter.drawRoundedRect(box, box.height() / 2, box.height() / 2)
        painter.setPen(QColor("white"))
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, self.text)

    # 왼쪽 버튼으로 끌어서 옮기기
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_from = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event):
        if self.drag_from is not None:
            self.move(event.globalPosition().toPoint() - self.drag_from)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_from = None

    # 오른쪽 버튼 메뉴
    def contextMenuEvent(self, event):
        self.make_menu().exec(event.globalPos())

    def make_menu(self):
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        show = menu.addAction("최고 기록 보이기")
        show.setCheckable(True)
        show.setChecked(self.show_best)
        show.toggled.connect(self.set_show_best)
        menu.addAction("최고 기록 지우기").triggered.connect(self.reset_best)
        menu.addSeparator()
        menu.addAction(self.quit_action(menu))
        return menu

    def quit_action(self, parent):
        action = QAction("끄기", parent)
        action.triggered.connect(QApplication.quit)
        return action


def main():
    app = QApplication(sys.argv)
    pet = Pet()
    keys = KeyCounter()
    keys.typed.connect(pet.on_typed)
    app.aboutToQuit.connect(keys.stop)
    app.aboutToQuit.connect(pet.save)
    pet.show()
    keys.start()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
