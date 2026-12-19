# 4계절 2D VTuber HTML 리깅 템플릿 (BOOTH Edition)

## 포함 파일
- `index.html` : 메인 템플릿 (4계절 의상·파티클·120fps 머리카락 물리·마이크 립싱크)
- `config.js` : 메모장으로 열어서 수정 가능한 설정 파일 (기본 계절, 마이크 감도, 바람, 배경)
- `rig_preview.html` : 분리된 레이어 ON/OFF 확인용 뷰어
- `vtuber_layers.psd` : Live2D Cubism / 포토샵용 레이어 분리 원본 PSD
- `layers/*.png` : 분리된 투명 PNG 파츠 16개
- `split_layers.py`, `split_layers_v2.py` : 이미지 자동 파츠 분리 Python 스크립트
- `vtuber_base.jpg` : 캐릭터 원화 샘플

## OBS 스튜디오에 바로 넣는 방법 (서버 불필요)
1. 압축을 푼 폴더의 경로를 유지한 채 OBS에서 **소스 추가 > 브라우저**를 선택합니다.
2. **로컬 파일(Local file)**을 체크하고 `index.html`을 선택합니다. (크기: `1024 x 1024`)
3. 화면에서 **투명 (OBS)** 버튼을 누른 뒤 **`H` 키**를 누르면 UI가 숨겨집니다.
4. 또는 URL/파일 경로 뒤에 파라미터를 붙여서 바로 실행할 수 있습니다:
   - `index.html?obs=1&season=winter&bg=transparent`
5. 마이크 입 움직임을 쓰려면 일반 브라우저에서 열어 마이크 권한을 허용하거나, OBS 브라우저 속성에서 오디오/마이크 권한을 활성화하세요.

## 단축키
- `1` ~ `4`: 봄 / 여름 / 가을 / 겨울 전환
- `Q` / `W` / `E` / `R`: 왼쪽 윙크 / 오른쪽 윙크 / 화남 / 웃는 눈
- `M`: 마이크 립싱크 ON/OFF
- `H`: OBS 방송용 UI 숨기기/보이기

## 참고 사항
- 웹/OBS 브라우저 소스 리깅은 압축 해제 후 바로 사용할 수 있습니다.
- VTube Studio(`.moc3`)에서 사용하려면 포함된 `vtuber_layers.psd`를 Live2D Cubism에 불러와 메쉬/파라미터를 내보내기 해야 합니다.
