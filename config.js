/**
 * 4계절 2D 버튜버 HTML 템플릿 설정 파일 (메모장으로 수정 가능)
 * OBS 브라우저 소스 URL 파라미터로도 덮어쓸 수 있습니다:
 * 예) index.html?obs=1&season=winter&bg=transparent
 */
window.VTUBER_CONFIG = {
  // 기본 계절: "spring" | "summer" | "autumn" | "winter"
  defaultSeason: "spring",

  // 배경 모드: "season" (계절 배경) | "transparent" (OBS 투명 배경) | "chroma" (초록 크로마키)
  backgroundMode: "season",

  // OBS 방송용 UI 숨김 시작 여부 (true / false)
  startInObsMode: false,

  // 물리 / 바람 설정
  windStrength: 0.35,   // 0.0 ~ 1.0
  physicsScale: 1.0,    // 0.3 ~ 1.6

  // 마이크 립싱크 설정
  micSensitivity: 1.8,  // 0.5 ~ 4.0 (높을수록 작은 소리에도 입이 열림)
  micThreshold: 0.03,   // 0.01 ~ 0.20 (잡음 무시 기준)
};
