"""art/sheet.png 를 네 장으로 자르고 얼룩을 지운다. 원본은 바꾸지 않는다."""
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

ART = Path(__file__).parent / "art"
# 칸 순서: 왼쪽 위, 오른쪽 위, 왼쪽 아래, 오른쪽 아래
NAMES = ["idle", "left", "right", "sleep"]
OUTLINE = (58, 36, 22)  # 외곽선과 같은 진한 갈색


def clean(cell):
    alpha = cell.getchannel("A")
    # 또렷한 부분(펫)과 바로 옆 1픽셀만 남기고, 떨어진 흐린 점은 지운다.
    solid = alpha.point(lambda a: 255 if a >= 128 else 0)
    near = solid.filter(ImageFilter.MaxFilter(3))
    alpha = ImageChops.multiply(alpha, near)

    # 가장자리의 반투명한 점에 섞인 빨강·초록을 외곽선 색으로 바꾼다.
    inside = solid.filter(ImageFilter.MinFilter(7))
    see_through = alpha.point(lambda a: 255 if a < 250 else 0)
    edge = ImageChops.multiply(see_through, ImageChops.invert(inside))
    rgb = cell.convert("RGB")
    rgb.paste(OUTLINE, mask=edge)

    result = Image.merge("RGBA", (*rgb.split(), alpha))
    empty = Image.new("RGBA", cell.size, (0, 0, 0, 0))
    return Image.composite(result, empty, alpha.point(lambda a: 255 if a else 0))


def main():
    sheet = Image.open(ART / "sheet.png").convert("RGBA")
    size = sheet.width // 2
    for i, name in enumerate(NAMES):
        x, y = i % 2 * size, i // 2 * size
        clean(sheet.crop((x, y, x + size, y + size))).save(ART / f"{name}.png")
        print(f"{name}.png {size}x{size}")


if __name__ == "__main__":
    main()
