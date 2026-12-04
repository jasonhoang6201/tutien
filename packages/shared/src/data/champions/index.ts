import type { ChampionDef } from '../../types';
import { TIEU_VIEM } from './tieuViem';

/** Thêm champion mới: tạo file data như tieuViem.ts rồi đăng ký ở đây. */
export const CHAMPIONS: Record<string, ChampionDef> = {
  [TIEU_VIEM.id]: TIEU_VIEM,
};
