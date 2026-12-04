import type { ElementId } from '../types';

export const ELEMENTS: Record<ElementId, { name: string; color: string }> = {
  hoa: { name: 'Hỏa', color: '#ff6a2b' },
  loi: { name: 'Lôi', color: '#b48cff' },
  the: { name: 'Thể', color: '#e3c27a' },
  kim: { name: 'Kim', color: '#cfd3da' },
  thuy: { name: 'Thủy', color: '#4fb3d9' },
  tho: { name: 'Thổ', color: '#b08a5a' },
  moc: { name: 'Mộc', color: '#6fbf5a' },
  am: { name: 'Ám', color: '#a56a98' },
  none: { name: 'Hỗn hợp', color: '#f2e6c9' },
};

// Vòng tương khắc ngũ hành, thêm Lôi (khắc Thủy, bị Thổ khắc). [CHỜ DUYỆT] docs/02 mục 3.
const BEATS: Partial<Record<ElementId, ElementId[]>> = {
  kim: ['moc'],
  moc: ['tho'],
  tho: ['thuy', 'loi'],
  thuy: ['hoa'],
  hoa: ['kim'],
  loi: ['thuy'],
};

/** Hệ số sát thương khi hệ `atk` đánh vào hệ `def`. */
export function elementMultiplier(atk: ElementId, def: ElementId): number {
  if (BEATS[atk]?.includes(def)) return 1.3;
  if (BEATS[def]?.includes(atk)) return 0.7;
  return 1;
}
