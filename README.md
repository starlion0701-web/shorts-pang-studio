# ⚡ 지식팡팡 쇼츠 팩토리 (ShortsPang AI Studio)

`지식팡팡(@jisikpangpang)` 스타일의 **유튜브 쇼츠 수익화 올인원 자동화 프로그램**입니다.
트렌드 발굴부터 후킹 대본, AI 이미지, 한국어 신경망 TTS, 저작권 프리 BGM·효과음, 1080×1920 MP4 렌더링, 쿠팡파트너스 제휴/SEO 고정댓글 생성, 유튜브 자동 업로드 및 매일 예약 오토파일럿까지 한 번에 처리합니다.

## 주요 기능
1. **🔥 실시간 트렌드 레이더 (`trend_radar.py`)**: `Tavily + Gemini`로 지금 뜨는 한국 생활꿀팁·꿀템·상식 주제를 바이럴 점수·예상 CTR·추천 제휴 상품과 함께 발굴
2. **✍️ 지식팡팡 스타일 바이럴 대본 & 수익화 패키지 (`script_engine.py`)**: 상단 2줄 후킹 배너, 5~8씬 나레이션·강조 자막, 제목 3안, 설명란(제휴 고지문 자동 포함), 고정댓글, 태그 자동 생성
3. **🎨 멀티소스 비주얼 + 무료 한국어 성우 + 저작권 프리 BGM (`media_engine.py`)**:
   - Gemini 네이티브 이미지 생성 + Pexels 스톡(선택) + 내 사진/상품 이미지 직접 업로드 + 고화질 그래픽 폴백
   - 무료 한국어 신경망 성우(`edge-tts` 8종) + ElevenLabs/OpenAI 선택 연동
   - 100% 저작권 프리 자체 합성 BGM(4가지 분위기) & 효과음(`pop`, `ding`, `whoosh`, `boom`)
4. **🎬 1080×1920 30fps 쇼츠 MP4 렌더링 (`video_renderer.py`)**: Ken Burns 줌·팬 모션, 상단 채널 배지·2줄 후킹 배너, 핵심 단어 컬러 하이라이트 자막, 진행 바, 썸네일 PNG, SRT 자막, 전체 ZIP 패키지 자동 출력
5. **💰 수익화 정책 안전 진단 & 월수익 시뮬레이터 (`monetization.py`)**: 유튜브 재사용 콘텐츠 방지 점검 + 쇼츠/제휴/롱폼 월수익 계산기
6. **📤 YouTube Data API v3 자동 업로드 & 매일 오토파일럿 (`youtube_uploader.py`, `scheduler_service.py`)**: OAuth 2.0 채널 연동, 예약 공개(`publishAt`), 첫 댓글·SRT 자동 등록, 다중 일괄 생산(Batch) & 매일 KST 자동 실행 스케줄러
7. **📊 Google Sheets / GAS 브리지 (`GAS/`)**: 스프레드시트 `주제큐`와 Cloud Run 배포 연동 지원

## 빠른 실행 (Windows)
1. `shorts-pang-studio\start_studio.bat` 더블클릭 (또는 터미널에서 아래 실행):
```powershell
cd shorts-pang-studio\server
..\..\ai-class-env\Scripts\python.exe main.py
```
2. 브라우저에서 `http://127.0.0.1:8018` 열기
