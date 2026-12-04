import type { OrbSlot } from '../types';
import { World, xpNeed } from './world';

// Trạng thái gửi từ server xuống client mỗi tick. Hiện là JSON; khi số quái lớn sẽ chuyển sang nhị phân.
export interface PlayerSnap {
  id: string; name: string; champ: string; x: number; y: number; face: number;
  hp: number; maxHp: number; st: number; maxSt: number; qi: number; maxQi: number;
  level: number; xp: number; xpNeed: number; points: number; realm: number; atCap: boolean;
  orbs: OrbSlot[]; cds: Record<string, number>; skills: Record<string, { unlocked: boolean; rank: number }>;
  casting: { combo: string; t: number; total: number } | null;
  weak: { kind: string; t: number; total: number; label: string } | null;
  lockT: number; dead: number; buffs: { damageUp: number; flight: number };
  fxColors: string[]; inventory: string[]; moving: boolean;
}
export interface EnemySnap { id: number; type: string; x: number; y: number; hp: number; max: number; elite: boolean; spawnT: number }
export interface Snapshot {
  tick: number; time: number; gameOver: boolean;
  nexus: { x: number; y: number; hp: number; max: number };
  wave: { n: number; state: string; timer: number; remaining: number };
  players: PlayerSnap[]; enemies: EnemySnap[];
  items: { id: number; kind: string; x: number; y: number }[];
}

const r2 = (v: number) => Math.round(v * 100) / 100;

export function snapshot(w: World): Snapshot {
  return {
    tick: w.tick, time: r2(w.time), gameOver: w.gameOver,
    nexus: { ...w.nexus, hp: Math.round(w.nexus.hp) },
    wave: { n: w.wave.n, state: w.wave.state, timer: r2(w.wave.timer), remaining: w.enemies.length + w.wave.queue.length },
    players: [...w.players.values()].map(p => ({
      id: p.id, name: p.name, champ: p.champ.id, x: r2(p.x), y: r2(p.y), face: r2(p.face),
      hp: Math.round(p.hp), maxHp: p.maxHp, st: Math.round(p.st), maxSt: p.maxSt, qi: Math.round(p.qi), maxQi: p.maxQi,
      level: p.level, xp: Math.round(p.xp), xpNeed: xpNeed(p.level), points: p.points, realm: p.realm, atCap: w.atCap(p),
      orbs: p.orbs, cds: Object.fromEntries(Object.entries(p.cds).map(([k, v]) => [k, r2(Math.max(0, v))])), skills: p.skills,
      casting: p.casting && { combo: p.casting.combo, t: r2(p.casting.t), total: p.casting.total },
      weak: p.weak && { kind: p.weak.kind, t: r2(p.weak.t), total: p.weak.total, label: p.weak.label },
      lockT: r2(Math.max(0, p.lockT)), dead: r2(p.dead), buffs: { damageUp: r2(p.buffs.damageUp), flight: r2(p.buffs.flight) },
      fxColors: p.fxColors, inventory: p.inventory, moving: !!p.moveTarget || p.moveDir.x !== 0 || p.moveDir.y !== 0,
    })),
    enemies: w.enemies.map(e => ({ id: e.id, type: e.type, x: r2(e.x), y: r2(e.y), hp: Math.round(e.hp), max: Math.round(e.max), elite: e.elite, spawnT: r2(e.spawnT) })),
    items: w.items.map(i => ({ ...i, x: r2(i.x), y: r2(i.y) })),
  };
}
