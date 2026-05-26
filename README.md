# SuPerTTS — Qt (PySide6)

Supertonic 3 기반 온디바이스 TTS 데스크톱 앱의 **모던 Qt 버전**입니다.
Tkinter 버전보다 훨씬 세련된 UI(사이드바 화자 선택, 검색/필터, 옵션 바, 감정 태그)를
제공하며, 기존 `supertonic` 파이썬 엔진을 그대로 같은 프로세스에서 사용합니다.

- UI: PySide6 (Qt 6) + Fluent 풍 스타일시트
- 오디오: Qt Multimedia(`QMediaPlayer`) — 크로스플랫폼
- 엔진: `supertonic` 인프로세스 (서버 불필요)
- 완전 로컬: 최초 모델 다운로드(~400MB) 외 외부 통신 없음

## 기능
- 31개 언어 + 자동감지(`na`), 내장 화자 10종 + 커스텀 보이스 JSON 가져오기
- 속도(0.5~2.0×) / 품질(빠름·보통·고품질) / 무음
- 감정 태그(`<laugh> <breath> <sigh> <scream>`) 삽입
- **재생 타임라인(시크 가능)** + 재생/일시정지/정지/WAV 저장
- **기록(History) 패널** — 최근 50개 합성을 저장(개별 파일), 클릭 재생/저장/일괄 삭제
- **다크/라이트 테마 토글** + 시스템 테마 감지(상태 영속)
- **앱 아이콘** 내장 (런타임 그리기 + Windows exe용 `icon.ico` 자동 생성)
- 비동기 합성(백그라운드 스레드) — UI 멈춤 없음
- 사용자 데이터: `~/.supertts_xplat/` (`voices/`, `history/`, `history.json`)

## 1) 개발 PC에서 실행 (Mac/Win/Linux)
```bash
cd SuPerTTS-Qt
pip install -r requirements.txt
python app.py
```
> 첫 합성 시 모델 다운로드/로드로 수십 초 걸릴 수 있습니다.

## 2) Windows 단일 실행파일(.exe) 만들기

PyInstaller는 **크로스 컴파일 불가** → Mac에서 Windows exe를 직접 못 만듭니다.

### 권장: GitHub Actions
1. 이 폴더를 **별도 저장소 루트**로 GitHub에 푸시.
2. **Actions** 탭 → **Build Windows EXE** → **Run workflow**.
3. 완료 후 **Artifacts → SuPerTTS-Qt-Windows** 다운로드 → 압축 풀면 `SuPerTTS.exe`.

> 워크플로 파일 푸시에는 토큰의 `workflow` 스코프가 필요합니다.

### 직접 빌드(각 OS에서)
```bash
python make_icon.py            # icon.ico 생성 (선택)
pyinstaller --onefile --windowed --name SuPerTTS --icon icon.ico --collect-all PySide6 app.py
```
- `--collect-all PySide6`: Qt 멀티미디어/플러그인 누락 방지.
- `--icon icon.ico`: 실행파일/작업표시줄 아이콘 적용. 생략 가능.
- 산출물은 `dist/`에 생성. Windows는 `SuPerTTS.exe`(파이썬 불필요).

## 커스텀(내 목소리) 보이스
무료 생성은 macOS 앱의 `docs/VOICE_BUILDER_GUIDE.md`와 동일합니다:
Colab GPU에서 `supertonic3-voice-clone`으로 `style_ttl`+`style_dp` JSON 생성 →
앱 좌측 **＋ 보이스 JSON 가져오기**. 저장 위치: `~/.supertts_xplat/voices/<이름>.json`.

## 참고
- PySide6 = Qt의 공식 파이썬 바인딩(LGPL). 상업 배포 시 LGPL 조건 확인.
- 모델: OpenRAIL-M (Supertone). 타인 목소리 복제는 동의 필요.
