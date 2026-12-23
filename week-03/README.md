# 모래벌레 데스크톱 펫

화면 오른쪽 아래에서 내 타자에 맞춰 머리로 버튼을 누르는 펫이야.

## 켜고 끄기
- 켜기: `dist` 폴더의 `모래벌레펫.exe`를 더블클릭한다. 켜질 때까지 몇 초 걸릴 수 있다.
- 옮기기: 펫을 마우스 왼쪽 버튼으로 끈다.
- 최고 기록 지우기, 보이기 켜고 끄기: 펫을 오른쪽 버튼으로 누르고 고른다.
- 끄기: 펫 오른쪽 위의 × 단추를 누른다. 또는 펫을 오른쪽 버튼으로 누르고 "끄기"를 고른다.

`.exe`는 커서 GitHub에 올리지 않는다. 아래 방법으로 직접 만든다.

## 펫이 하는 일
- 키를 칠 때마다 왼쪽, 오른쪽으로 번갈아 버튼을 누른다.
- 1분에 몇 타 속도인지와 최고 기록을 보여 준다.
- 쉴 때 얼굴이 마우스를 따라온다.
- 쉬면 숨을 쉬고, 1분 동안 안 치면 잠든다.

## 지키는 것
- 어떤 키를 눌렀는지는 저장하지도, 보내지도 않는다. 몇 번 쳤는지만 센다.
- 저장하는 것은 최고 기록 숫자 하나뿐이다. 프로그램 옆 `best.txt`에 있다.
- 인터넷을 쓰지 않는다.

## 직접 만들기
PowerShell로 `week-03` 폴더에서 차례대로 실행한다.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install Pillow PySide6-Essentials pynput pyinstaller

# 그림을 새로 자를 때만
.venv\Scripts\python cut_sheet.py

# 바로 켜 보기
.venv\Scripts\python pet.py

# .exe 만들기
.venv\Scripts\pyinstaller --noconfirm --onefile --windowed --name 모래벌레펫 --add-data "art/idle.png;art" --add-data "art/left.png;art" --add-data "art/right.png;art" --add-data "art/sleep.png;art" pet.py
```
