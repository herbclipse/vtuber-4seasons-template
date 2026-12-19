/**
 * 4계절 2D 버튜버 HTML 템플릿 설정 파일 (메모장으로 수정 가능)
 * 또는 화면 우측 하단 'OBS URL 복사' 버튼을 누르면 모든 설정이 URL에 자동 저장됩니다.
 */
window.VTUBER_CONFIG = {
  // 기본 계절: "spring" | "summer" | "autumn" | "winter"
  defaultSeason: "spring",

  // 배경 모드: "season" | "transparent" | "chroma"
  backgroundMode: "season",

  // OBS 방송용 UI 숨김 시작 여부
  startInObsMode: false,

  // 커스텀 색상 ("original" 또는 "#ff9ec4" 같은 HEX 코드)
  hairColor: "original",
  eyeColor: "original",

  // 기본 착용 소품 배열: ["glasses", "headset", "cat", "ribbon", "mic"]
  accessories: [],

  // 책상/키보드 손 모드 (true / false)
  deskMode: false,

  // UI 언어: ""(브라우저 자동) | "ko" | "en" | "ja"  /  UI language
  language: "",

  // 확대 배율 (1.0 = 100%), 좌우 반전  /  zoom & mirror
  zoom: 1.0,
  flip: false,

  // 물리 / 바람 설정
  windStrength: 0.35,
  physicsScale: 1.0,

  // 마이크 립싱크 설정
  micSensitivity: 1.8,
  micThreshold: 0.03,
};
