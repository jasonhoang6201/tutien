// Mọi khoảng cách tính bằng mét, thời gian bằng giây. Client tự quy đổi ra pixel khi vẽ,
// nên đổi độ phân giải hoặc cỡ sprite không ảnh hưởng logic.

export type ElementId = 'hoa' | 'loi' | 'the' | 'kim' | 'thuy' | 'tho' | 'moc' | 'am' | 'none';
export type OrbSlot = 'Q' | 'W' | 'E';

export interface OrbDef {
  element: ElementId;
  label: string;
  /** Tài nguyên mỗi viên đóng góp vào chi phí skill. */
  cost: { stamina: number; qi: number };
}

export interface RealmDef {
  name: string;
  /** Tấn thăng vào cảnh giới này bằng cách nào. */
  breakthrough: 'none' | 'meditate' | 'tribulation';
}

/** Các khối hiệu ứng dùng chung; skill của mọi champion ghép từ đây. */
export type SkillEffect =
  | { kind: 'nova'; radius: number; damage: number; pulses: number; interval: number; knockback: number }
  | { kind: 'wave'; range: number; speed: number; width0: number; widthGrow: number; damage: number; knockback: number }
  | { kind: 'dash'; distance: number; damage: number; hitWidth: number; stun: number; iframes: number }
  | { kind: 'lotus'; maxRange: number; speed: number; radius: number; damage: number; perExtraColor: number }
  | { kind: 'seal'; maxRange: number; delay: number; radius: number; damage: number; stun: number }
  | { kind: 'pull'; range: number; halfAngle: number; damage: number; stun: number }
  | { kind: 'sweep'; radius: number; damage: number; knockback: number }
  | { kind: 'push'; range: number; speed: number; radius: number; tickDamage: number; tick: number }
  | { kind: 'buff'; buff: 'damageUp' | 'flight'; duration: number; hpCostPct: number };

export interface SkillDef {
  /** Khóa tổ hợp đã sắp theo thứ tự Q, W, E (vd 'QQE', 'QWW'). */
  combo: string;
  name: string;
  element: ElementId;
  cooldown: number;
  /** Thời gian niệm ở bậc cảnh giới thấp nhất; giảm 25% mỗi bậc. */
  castTime: number;
  minRealm: number;
  desc: string;
  effect: SkillEffect;
}

export interface ChampionDef {
  id: string;
  name: string;
  qiName: string;
  /** Mét/giây. */
  moveSpeed: number;
  radius: number;
  baseHp: number;
  hpPerLevel: number;
  baseStamina: number;
  staminaPerLevel: number;
  baseQi: number;
  qiPerLevel: number;
  orbs: Record<OrbSlot, OrbDef>;
  realms: RealmDef[];
  skills: SkillDef[];
  /** Cơ chế riêng, gắn bằng id (vd 'di-hoa'). Module xử lý nằm trong sim/mechanics. */
  mechanics: string[];
  /** Màu lửa/khí mặc định trước khi có cơ chế đổi màu. */
  baseFxColor: string;
}

export interface EnemyDef {
  id: string;
  name: string;
  element: ElementId;
  hp: number;
  speed: number;
  damage: number;
  radius: number;
  xp: number;
  movement: 'ground' | 'swim' | 'fly';
}

/** Thao tác người chơi gửi lên. Chỉ gửi khi có thay đổi (event), không gửi mỗi tick. */
export type InputEvent =
  | { t: 'moveTo'; x: number; y: number }
  | { t: 'moveDir'; x: number; y: number }
  | { t: 'stop' }
  | { t: 'orb'; slot: OrbSlot }
  | { t: 'invoke'; aimX: number; aimY: number }
  | { t: 'breakthrough' }
  | { t: 'learn'; combo: string }
  | { t: 'useItem'; slot: number }
  /** Chỉ có tác dụng khi world.debug = true (chơi offline để thử). */
  | { t: 'debug'; cmd: 'xp' | 'realm' | 'unlockAll' | 'wave' | 'stress' | 'heal' | 'diHoa' };

/** Sự kiện sim phát ra cho client vẽ hiệu ứng / hiện chữ. Không ảnh hưởng logic. */
export type FxEvent =
  | { t: 'skill'; pid: string; combo: string; x: number; y: number; ax: number; ay: number; colors: string[]; tier: number }
  | { t: 'hit'; x: number; y: number; dmg: number; mult: number; element: ElementId }
  | { t: 'kill'; x: number; y: number; enemy: string }
  | { t: 'khiLoan'; pid: string; x: number; y: number }
  | { t: 'notice'; pid: string; text: string }
  | { t: 'levelUp'; pid: string; level: number }
  | { t: 'realmUp'; pid: string; realm: number }
  | { t: 'strike'; x: number; y: number }
  | { t: 'strikeWarn'; x: number; y: number; delay: number }
  | { t: 'bolt'; x: number; y: number; target: number; color: string }
  | { t: 'spawn'; id: number; how: 'ground' | 'swim' | 'fly' | 'edge' }
  | { t: 'wave'; n: number };
