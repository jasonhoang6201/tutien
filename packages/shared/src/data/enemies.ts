import type { EnemyDef } from '../types';

// docs/02 mục 6 [CHỜ DUYỆT].
export const ENEMIES: Record<string, EnemyDef> = {
  lang: { id: 'lang', name: 'Thiết Giáp Lang', element: 'kim', hp: 42, speed: 2.25, damage: 7, radius: 0.38, xp: 3, movement: 'ground' },
  xa: { id: 'xa', name: 'Thủy Xà', element: 'thuy', hp: 34, speed: 1.9, damage: 6, radius: 0.32, xp: 3, movement: 'swim' },
  thach: { id: 'thach', name: 'Thạch Giáp Thú', element: 'tho', hp: 120, speed: 1.2, damage: 13, radius: 0.5, xp: 7, movement: 'ground' },
  buc: { id: 'buc', name: 'Huyết Bức', element: 'am', hp: 22, speed: 3, damage: 5, radius: 0.32, xp: 2, movement: 'fly' },
};
