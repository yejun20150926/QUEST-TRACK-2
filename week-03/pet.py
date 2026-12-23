"""모래벌레 데스크톱 펫. 화면 오른쪽 아래에 떠 있는다."""
import sys
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QAction, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QWidget

ART = Path(__file__).parent / "art"
PET_SIZE = 200  # 펫 크기(픽셀)
TOP_SPACE = 6  # 숨 쉴 때 머리가 잘리지 않게 남겨 두는 자리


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
        self.setFixedSize(PET_SIZE, TOP_SPACE + PET_SIZE)

        self.pictures = {
            name: self.load(name) for name in ("idle", "left", "right", "sleep")
        }
        self.pose = "idle"
        self.drag_from = None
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

    def move_to_corner(self):
        # availableGeometry 는 작업 표시줄을 뺀 화면이다.
        area = QApplication.primaryScreen().availableGeometry()
        self.move(
            area.right() + 1 - self.width(), area.bottom() + 1 - self.height()
        )

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        picture = self.pictures[self.pose]
        place = QRectF(0, TOP_SPACE, PET_SIZE, PET_SIZE)
        painter.drawPixmap(place, picture, QRectF(picture.rect()))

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

    # 오른쪽 버튼으로 끄기
    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.addAction(self.quit_action(menu))
        menu.exec(event.globalPos())

    def quit_action(self, parent):
        action = QAction("끄기", parent)
        action.triggered.connect(QApplication.quit)
        return action


def main():
    app = QApplication(sys.argv)
    pet = Pet()
    pet.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
