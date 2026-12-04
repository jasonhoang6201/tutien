// Quy đổi mét (logic) sang pixel (vẽ). Đổi PX_PER_M hoặc VIEW_HEIGHT không ảnh hưởng logic trận.
export const PX_PER_M = 16;
/** Chiều cao vùng nhìn tính bằng pixel gốc; camera zoom = chiều cao màn hình / giá trị này (làm tròn). */
export const VIEW_HEIGHT = 300;
export const m2px = (m: number) => m * PX_PER_M;
export const px2m = (px: number) => px / PX_PER_M;

export interface Settings {
  preset: 'mouse' | 'keys';
  lighting: boolean;
  bloom: boolean;
  grade: boolean;
  vignette: boolean;
  tiltShift: boolean;
  showPerf: boolean;
}
const DEFAULTS: Settings = { preset: 'mouse', lighting: true, bloom: true, grade: true, vignette: true, tiltShift: false, showPerf: true };
export function loadSettings(): Settings {
  try { return { ...DEFAULTS, ...JSON.parse(localStorage.getItem('tutien-settings') || '{}') }; } catch { return { ...DEFAULTS }; }
}
export function saveSettings(s: Settings) { try { localStorage.setItem('tutien-settings', JSON.stringify(s)); } catch { /* trình duyệt chặn storage */ } }
