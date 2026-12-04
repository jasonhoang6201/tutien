import type { ChampionDef, ElementId, FxEvent, InputEvent, OrbSlot, SkillDef } from '../types';
import { elementMultiplier } from '../data/elements';
import { ENEMIES } from '../data/enemies';
import { CHAMPIONS } from '../data/champions';
import { DI_HOA } from '../data/diHoa';
import { Rng } from './rng';

/** Server và client offline đều chạy cùng nhịp này. */
export const SIM_HZ = 20;
export const DT = 1 / SIM_HZ;

export const MAP_W = 80; // mét
export const MAP_H = 50;
export const MAX_LEVEL = 30;
export const LEVELS_PER_REALM = 3;

export const xpNeed = (l: number) => Math.round(16 + l * l * 1.6 + l * 7);
export const realmOf = (level: number) => Math.min(9, Math.floor((level - 1) / LEVELS_PER_REALM));
export const tierOf = (realm: number) => Math.min(3, Math.floor(realm / 3));
export const comboKey = (orbs: OrbSlot[]) => {
  let q = 0, w = 0, e = 0;
  for (const o of orbs) { if (o === 'Q') q++; else if (o === 'W') w++; else e++; }
  return 'Q'.repeat(q) + 'W'.repeat(w) + 'E'.repeat(e);
};

export interface Vec { x: number; y: number }

export interface Player {
  id: string; name: string; champ: ChampionDef;
  x: number; y: number; face: number;
  hp: number; maxHp: number; st: number; maxSt: number; qi: number; maxQi: number;
  level: number; xp: number; points: number; realm: number;
  orbs: OrbSlot[];
  cds: Record<string, number>;
  skills: Record<string, { unlocked: boolean; rank: number }>;
  orbRanks: Record<OrbSlot, number>;
  casting: { combo: string; t: number; total: number; ax: number; ay: number } | null;
  weak: { kind: 'meditate' | 'tribulation' | 'refine'; t: number; total: number; label: string; strikeT: number; item?: string } | null;
  lockT: number; iframes: number; autoT: number; dead: number;
  buffs: { damageUp: number; flight: number };
  moveTarget: Vec | null; moveDir: Vec;
  fxColors: string[];
  inventory: string[];
}

export interface Enemy {
  id: number; type: string; x: number; y: number; hp: number; max: number;
  kx: number; ky: number; stun: number; atkT: number; elite: boolean; spawnT: number;
}

interface Effect { update(w: World): boolean | void }

export interface WorldItem { id: number; kind: string; x: number; y: number }

export class World {
  time = 0;
  tick = 0;
  debug = false;
  readonly rng: Rng;
  readonly players = new Map<string, Player>();
  enemies: Enemy[] = [];
  items: WorldItem[] = [];
  nexus = { x: MAP_W / 2, y: MAP_H / 2, hp: 1000, max: 1000 };
  wave = { n: 0, state: 'break' as 'break' | 'spawn', timer: 8, queue: [] as string[], spawnT: 0, since: 0 };
  gameOver = false;
  private fx: FxEvent[] = [];
  private effects: Effect[] = [];
  private nextId = 1;

  constructor(seed = 1204) { this.rng = new Rng(seed); }

  // ---------- người chơi ----------
  addPlayer(id: string, name: string, champId: string): Player {
    const champ = CHAMPIONS[champId] ?? CHAMPIONS['tieu-viem']!;
    const p: Player = {
      id, name, champ, x: this.nexus.x + (this.players.size - 1.5) * 1.2, y: this.nexus.y + 2.5, face: Math.PI / 2,
      hp: 0, maxHp: 0, st: 0, maxSt: 0, qi: 0, maxQi: 0, level: 1, xp: 0, points: 0, realm: 0,
      orbs: [], cds: {}, skills: {}, orbRanks: { Q: 0, W: 0, E: 0 },
      casting: null, weak: null, lockT: 0, iframes: 0, autoT: 0, dead: 0,
      buffs: { damageUp: 0, flight: 0 }, moveTarget: null, moveDir: { x: 0, y: 0 },
      fxColors: [champ.baseFxColor], inventory: [],
    };
    for (const s of champ.skills) p.skills[s.combo] = { unlocked: s.minRealm === 0, rank: 0 };
    this.recalc(p); p.hp = p.maxHp; p.st = p.maxSt; p.qi = p.maxQi;
    this.players.set(id, p);
    if (champ.mechanics.includes('di-hoa') && this.items.length === 0) { this.dropDiHoa('thanhlien'); this.dropDiHoa('cotlinh'); }
    return p;
  }
  removePlayer(id: string) { this.players.delete(id); }

  private recalc(p: Player) {
    const l = p.level - 1, c = p.champ, f = p.maxHp ? p.hp / p.maxHp : 1;
    p.maxHp = c.baseHp + c.hpPerLevel * l; p.maxSt = c.baseStamina + c.staminaPerLevel * l; p.maxQi = c.baseQi + c.qiPerLevel * l;
    p.realm = realmOf(p.level); p.hp = Math.min(p.maxHp, Math.max(p.hp, f * p.maxHp));
  }
  atCap(p: Player) { return p.level % LEVELS_PER_REALM === 0 && p.level < MAX_LEVEL && p.xp >= xpNeed(p.level); }

  // ---------- input ----------
  applyInput(pid: string, ev: InputEvent) {
    const p = this.players.get(pid); if (!p || this.gameOver) return;
    switch (ev.t) {
      case 'moveTo': p.moveTarget = { x: clampX(ev.x), y: clampY(ev.y) }; p.moveDir = { x: 0, y: 0 }; break;
      case 'moveDir': { const l = Math.hypot(ev.x, ev.y); p.moveDir = l > 0 ? { x: ev.x / l, y: ev.y / l } : { x: 0, y: 0 }; p.moveTarget = null; break; }
      case 'stop': p.moveTarget = null; p.moveDir = { x: 0, y: 0 }; break;
      case 'orb': if (!p.dead && p.lockT <= 0) { p.orbs.push(ev.slot); if (p.orbs.length > 3) p.orbs.shift(); } break;
      case 'invoke': this.invoke(p, ev.aimX, ev.aimY); break;
      case 'breakthrough': this.breakthrough(p); break;
      case 'learn': this.learn(p, ev.combo); break;
      case 'useItem': this.useItem(p, ev.slot); break;
      case 'debug': if (this.debug) this.debugCmd(p, ev.cmd); break;
    }
  }

  private learn(p: Player, combo: string) {
    const def = p.champ.skills.find(s => s.combo === combo), st = p.skills[combo];
    if (!def || !st || p.points < 1) return;
    if (!st.unlocked) { if (p.realm < def.minRealm) return; st.unlocked = true; p.points--; }
    else if (st.rank < 3) { st.rank++; p.points--; }
  }

  private invoke(p: Player, ax: number, ay: number) {
    if (p.dead || p.lockT > 0 || p.casting) return;
    if (p.weak) return this.emit({ t: 'notice', pid: p.id, text: 'Đang tu luyện: chỉ đánh thường được' });
    if (p.orbs.length < 3) return this.emit({ t: 'notice', pid: p.id, text: 'Cần đủ 3 nguyên tố' });
    const combo = comboKey(p.orbs), def = p.champ.skills.find(s => s.combo === combo), st = p.skills[combo];
    if (!def || !st?.unlocked) { // Khí loạn: docs/02 mục 4
      p.lockT = 1.2; p.orbs = []; return this.emit({ t: 'khiLoan', pid: p.id, x: p.x, y: p.y });
    }
    if ((p.cds[combo] ?? 0) > 0) return this.emit({ t: 'notice', pid: p.id, text: 'Đang hồi' });
    const cost = this.skillCost(p, combo);
    if (p.st < cost.stamina) return this.emit({ t: 'notice', pid: p.id, text: 'Không đủ thể lực' });
    if (p.qi < cost.qi) return this.emit({ t: 'notice', pid: p.id, text: 'Không đủ ' + p.champ.qiName.toLowerCase() });
    p.st -= cost.stamina; p.qi -= cost.qi; p.cds[combo] = def.cooldown;
    const castT = def.castTime * (1 - 0.25 * tierOf(p.realm));
    if (castT > 0.05) p.casting = { combo, t: 0, total: castT, ax, ay };
    else this.fire(p, def, ax, ay);
  }

  /** Chi phí skill = tổng chi phí từng viên trong tổ hợp. */
  skillCost(p: Player, combo: string) {
    let stamina = 0, qi = 0;
    for (const ch of combo) { const o = p.champ.orbs[ch as OrbSlot]; stamina += o.cost.stamina; qi += o.cost.qi; }
    return { stamina, qi };
  }

  private power(p: Player, combo: string) {
    let o = 0; for (const ch of combo) o += p.orbRanks[ch as OrbSlot];
    return (1 + 0.25 * (p.skills[combo]?.rank ?? 0)) * (1 + 0.07 * o);
  }
  private dmgMult(p: Player) { return (1 + 0.09 * (p.level - 1)) * (1 + 0.3 * tierOf(p.realm)) * (p.buffs.damageUp > 0 ? 1.5 : 1); }

  // ---------- thi triển ----------
  private fire(p: Player, def: SkillDef, ax: number, ay: number) {
    const e = def.effect, sz = 1 + 0.2 * tierOf(p.realm), pw = this.power(p, def.combo), el = def.element;
    let dx = ax - p.x, dy = ay - p.y; const dl = Math.hypot(dx, dy);
    if (dl < 0.01) { dx = Math.cos(p.face); dy = Math.sin(p.face); } else { dx /= dl; dy /= dl; }
    p.face = Math.atan2(dy, dx);
    const fxBase = { t: 'skill' as const, pid: p.id, combo: def.combo, x: p.x, y: p.y, colors: p.fxColors.slice(), tier: tierOf(p.realm) };
    switch (e.kind) {
      case 'nova': {
        let i = 0, acc = 0;
        this.addEffect({ update: (w) => {
          acc -= DT; if (acc > 0) return; acc = e.interval;
          const r = (e.radius + i * 0.5) * sz;
          w.forEnemiesIn(p.x, p.y, r, en => w.damage(p, en, e.damage * pw, el, knock(en, p.x, p.y, e.knockback)));
          if (++i >= e.pulses) return true;
        } });
        this.emit({ ...fxBase, ax: p.x, ay: p.y }); break;
      }
      case 'wave': {
        const ox = p.x, oy = p.y, max = e.range * sz, hit = new Set<number>();
        let dist = 0.4;
        this.addEffect({ update: (w) => {
          dist += e.speed * DT; const wd = (e.width0 + dist * e.widthGrow) * sz, fx = ox + dx * dist, fy = oy + dy * dist;
          w.forEnemiesIn(fx, fy, wd + 0.5, en => {
            if (hit.has(en.id)) return; const al = (en.x - ox) * dx + (en.y - oy) * dy;
            if (al < dist - 1.2 || al > dist + 0.5) return; hit.add(en.id);
            w.damage(p, en, e.damage * pw, el, { kx: dx * e.knockback, ky: dy * e.knockback });
          });
          if (dist >= max) return true;
        } });
        this.emit({ ...fxBase, ax: ox + dx * max, ay: oy + dy * max }); break;
      }
      case 'dash': {
        const x1 = p.x, y1 = p.y, len = Math.max(3.5, Math.min(e.distance * sz, dl || e.distance * sz));
        const x2 = clampX(x1 + dx * len), y2 = clampY(y1 + dy * len);
        p.x = x2; p.y = y2; p.iframes = e.iframes; p.moveTarget = null;
        this.forEnemiesIn((x1 + x2) / 2, (y1 + y2) / 2, len / 2 + e.hitWidth, en => {
          if (segDist(en.x, en.y, x1, y1, x2, y2) < e.hitWidth + 0.3) this.damage(p, en, e.damage * pw, el, { stun: e.stun });
        });
        this.emit({ ...fxBase, x: x1, y: y1, ax: x2, ay: y2 }); break;
      }
      case 'pull': {
        const range = e.range * sz, cos = Math.cos(e.halfAngle);
        this.forEnemiesIn(p.x, p.y, range, en => {
          const ex = en.x - p.x, ey = en.y - p.y, l = Math.hypot(ex, ey) || 1;
          if ((ex * dx + ey * dy) / l < cos) return;
          const pull = Math.max(0, l - 1) * 3.2; en.kx -= ex / l * pull; en.ky -= ey / l * pull;
          this.damage(p, en, e.damage * pw, el, { stun: e.stun });
        });
        this.emit({ ...fxBase, ax: p.x + dx * range, ay: p.y + dy * range }); break;
      }
      case 'sweep': {
        const r = e.radius * sz;
        this.forEnemiesIn(p.x, p.y, r, en => this.damage(p, en, e.damage * pw, el, knock(en, p.x, p.y, e.knockback)));
        this.emit({ ...fxBase, ax: p.x + dx, ay: p.y + dy }); break;
      }
      case 'lotus': {
        const dist = Math.min(e.maxRange, Math.max(2, dl || 7)), tx = clampX(p.x + dx * dist), ty = clampY(p.y + dy * dist);
        const n = p.fxColors.length, r = e.radius * sz * (1 + 0.12 * (n - 1));
        let prog = 0;
        this.addEffect({ update: (w) => {
          prog += e.speed * DT / dist; if (prog < 1) return;
          w.forEnemiesIn(tx, ty, r, en => w.damage(p, en, e.damage * pw * (1 + e.perExtraColor * (n - 1)), el, knock(en, tx, ty, 12)));
          return true;
        } });
        this.emit({ ...fxBase, ax: tx, ay: ty }); break;
      }
      case 'seal': {
        const dist = Math.min(e.maxRange, dl || 6), tx = clampX(p.x + dx * dist), ty = clampY(p.y + dy * dist), r = e.radius * sz;
        let t = 0;
        this.addEffect({ update: (w) => {
          t += DT; if (t < e.delay) return;
          w.forEnemiesIn(tx, ty, r, en => w.damage(p, en, e.damage * pw, el, { stun: e.stun, ...knock(en, tx, ty, 5) }));
          return true;
        } });
        this.emit({ ...fxBase, ax: tx, ay: ty }); break;
      }
      case 'push': {
        const ox = p.x, oy = p.y, max = e.range * sz, rad = e.radius * sz;
        let dist = 0, tick = 0;
        this.addEffect({ update: (w) => {
          dist += e.speed * DT; tick -= DT; const x = ox + dx * dist, y = oy + dy * dist, doTick = tick <= 0;
          if (doTick) tick = e.tick;
          w.forEnemiesIn(x, y, rad, en => { en.kx += dx * 16 * DT * 4; en.ky += dy * 16 * DT * 4; if (doTick) w.damage(p, en, e.tickDamage * pw, el); });
          if (dist >= max) return true;
        } });
        this.emit({ ...fxBase, ax: ox + dx * max, ay: oy + dy * max }); break;
      }
      case 'buff': {
        p.buffs[e.buff] = e.duration; if (e.hpCostPct) p.hp = Math.max(1, p.hp - p.maxHp * e.hpCostPct);
        this.emit({ ...fxBase, ax: p.x, ay: p.y }); break;
      }
    }
  }

  private addEffect(e: Effect) { this.effects.push(e); }

  // ---------- sát thương ----------
  /** p = null: sát thương từ môi trường (sét lôi kiếp), không nhân chỉ số người chơi. */
  damage(p: Player | null, en: Enemy, base: number, el: ElementId, o?: { kx?: number; ky?: number; stun?: number }) {
    if (en.hp <= 0 || en.spawnT > 0) return;
    const def = ENEMIES[en.type]!, m = elementMultiplier(el, def.element);
    const d = base * (p ? this.dmgMult(p) : 1) * m * (0.9 + this.rng.next() * 0.2);
    en.hp -= d;
    if (o?.kx) en.kx += o.kx; if (o?.ky) en.ky += o.ky;
    if (o?.stun) en.stun = Math.max(en.stun, o.stun);
    this.emit({ t: 'hit', x: en.x, y: en.y, dmg: Math.round(d), mult: m, element: el });
    if (en.hp <= 0) this.kill(en);
  }
  private kill(en: Enemy) {
    const def = ENEMIES[en.type]!;
    this.emit({ t: 'kill', x: en.x, y: en.y, enemy: en.type });
    // Co-op: mọi người còn sống đều nhận tu vi.
    for (const p of this.players.values()) if (!p.dead) this.gainXp(p, def.xp * (en.elite ? 4 : 1));
  }
  hurtPlayer(p: Player, d: number) {
    if (p.dead || p.iframes > 0) return;
    if (p.weak) d *= 1.5;
    p.hp -= d;
    if (p.hp <= 0) { p.hp = 0; p.dead = 5; p.weak = null; p.casting = null; p.orbs = []; this.emit({ t: 'notice', pid: p.id, text: 'Trọng thương, hồi phục sau 5 giây' }); }
  }

  // ---------- tu vi, tấn thăng ----------
  private gainXp(p: Player, v: number) {
    if (p.level >= MAX_LEVEL) return;
    const wasCap = this.atCap(p); p.xp += v;
    while (p.level < MAX_LEVEL) {
      const need = xpNeed(p.level); if (p.xp < need) break;
      if (p.level % LEVELS_PER_REALM === 0) { p.xp = need; break; }
      p.xp -= need; p.level++; p.points++; this.recalc(p); p.hp = Math.min(p.maxHp, p.hp + p.maxHp * 0.2);
      this.emit({ t: 'levelUp', pid: p.id, level: p.level });
    }
    if (!wasCap && this.atCap(p)) this.emit({ t: 'notice', pid: p.id, text: 'Bình cảnh: nhấn B để tấn thăng' });
  }
  private breakthrough(p: Player) {
    if (p.dead || p.weak || !this.atCap(p)) return;
    const next = p.champ.realms[p.realm + 1]!, trib = next.breakthrough === 'tribulation';
    p.weak = { kind: trib ? 'tribulation' : 'meditate', t: 0, total: trib ? 7 : 4, label: (trib ? 'Độ lôi kiếp · ' : 'Tấn thăng · ') + next.name, strikeT: 0.5 };
    p.casting = null; p.moveTarget = null;
  }
  private finishWeak(p: Player) {
    const w = p.weak!; p.weak = null;
    if (w.kind === 'refine') {
      const d = DI_HOA[w.item!]; if (d && !p.fxColors.includes(d.color)) p.fxColors.push(d.color);
      this.emit({ t: 'notice', pid: p.id, text: 'Luyện hóa thành công: ' + (d?.name ?? '') });
      return;
    }
    p.xp = 0; p.level++; p.points++; this.recalc(p); p.hp = p.maxHp; p.st = p.maxSt; p.qi = p.maxQi;
    this.emit({ t: 'realmUp', pid: p.id, realm: p.realm });
  }

  // ---------- dị hỏa (cơ chế riêng của champion có 'di-hoa') ----------
  dropDiHoa(kind: string, near?: Vec): void {
    const x = near ? clampX(near.x + 2) : 4 + this.rng.next() * (MAP_W - 8);
    const y = near ? clampY(near.y) : 4 + this.rng.next() * (MAP_H - 8);
    if (!near && Math.hypot(x - this.nexus.x, y - this.nexus.y) < 15) return this.dropDiHoa(kind);
    this.items.push({ id: this.nextId++, kind, x, y });
  }
  private useItem(p: Player, slot: number) {
    const kind = p.inventory[slot]; if (!kind || p.dead || p.weak) return;
    p.inventory.splice(slot, 1);
    p.weak = { kind: 'refine', t: 0, total: 6, label: 'Luyện hóa ' + (DI_HOA[kind]?.name ?? ''), strikeT: 0, item: kind };
    p.casting = null;
  }

  // ---------- bước mô phỏng ----------
  step() {
    if (this.gameOver) return;
    this.time += DT; this.tick++;
    for (const p of this.players.values()) this.stepPlayer(p);
    for (let i = this.effects.length - 1; i >= 0; i--) {
      if (this.effects[i]!.update(this)) this.effects.splice(i, 1);
    }
    this.stepEnemies(); this.stepWave();
    if (this.nexus.hp <= 0) { this.nexus.hp = 0; this.gameOver = true; }
  }

  private stepPlayer(p: Player) {
    if (p.dead > 0) {
      p.dead -= DT;
      if (p.dead <= 0) { p.dead = 0; p.hp = p.maxHp; p.st = p.maxSt; p.qi = p.maxQi; p.x = this.nexus.x; p.y = this.nexus.y + 2.5; p.iframes = 2; }
      return;
    }
    const c = p.champ;
    let mx = p.moveDir.x, my = p.moveDir.y;
    if (p.moveTarget) { mx = p.moveTarget.x - p.x; my = p.moveTarget.y - p.y; if (Math.hypot(mx, my) < 0.1) { p.moveTarget = null; mx = my = 0; } }
    const l = Math.hypot(mx, my);
    if (l > 0) {
      const spd = c.moveSpeed * (p.weak ? 0.4 : 1) * (p.casting ? 0.45 : 1) * (p.buffs.flight > 0 ? 1.8 : 1);
      const step = Math.min(spd * DT, p.moveTarget ? l : Infinity);
      p.x = clampX(p.x + mx / l * step); p.y = clampY(p.y + my / l * step); p.face = Math.atan2(my, mx);
    }
    p.st = Math.min(p.maxSt, p.st + (13 + 0.5 * p.level) * DT);
    p.qi = Math.min(p.maxQi, p.qi + (6 + 0.45 * p.level) * DT * (p.weak ? 1.6 : 1));
    p.hp = Math.min(p.maxHp, p.hp + 1.2 * DT);
    for (const k in p.cds) if (p.cds[k]! > 0) p.cds[k]! -= DT;
    if (p.lockT > 0) p.lockT -= DT; if (p.iframes > 0) p.iframes -= DT;
    if (p.buffs.damageUp > 0) p.buffs.damageUp -= DT; if (p.buffs.flight > 0) p.buffs.flight -= DT;
    if (p.casting) {
      p.casting.t += DT;
      if (p.casting.t >= p.casting.total) { const cs = p.casting; p.casting = null; const def = c.skills.find(s => s.combo === cs.combo); if (def) this.fire(p, def, cs.ax, cs.ay); }
    }
    if (p.weak) {
      const w = p.weak; w.t += DT;
      if (w.kind === 'tribulation') {
        w.strikeT -= DT;
        if (w.strikeT <= 0) {
          w.strikeT = 0.42;
          const aimed = this.rng.next() < 0.4, sx = p.x + (aimed ? 0 : (this.rng.next() - 0.5) * 5.6), sy = p.y + (aimed ? 0 : (this.rng.next() - 0.5) * 3.8);
          this.strike(sx, sy);
        }
      }
      if (w.t >= w.total) this.finishWeak(p);
    }
    // đánh thường tự động
    p.autoT -= DT;
    if (p.autoT <= 0) {
      let best: Enemy | null = null, bd = 6;
      for (const en of this.enemies) { if (en.hp <= 0 || en.spawnT > 0) continue; const d = Math.hypot(en.x - p.x, en.y - p.y); if (d < bd) { bd = d; best = en; } }
      if (best) {
        p.autoT = 0.62; const target = best, travel = bd / 14;
        this.emit({ t: 'bolt', x: p.x, y: p.y, target: target.id, color: p.fxColors[p.fxColors.length - 1]! });
        let tt = 0;
        this.addEffect({ update: (w) => { tt += DT; if (tt < travel) return; w.damage(p, target, 8, c.orbs.Q.element); return true; } });
      } else p.autoT = 0.1;
    }
    // nhặt dị hỏa: chỉ champion có cơ chế 'di-hoa'
    if (c.mechanics.includes('di-hoa')) {
      for (let i = this.items.length - 1; i >= 0; i--) {
        const it = this.items[i]!;
        if (Math.hypot(it.x - p.x, it.y - p.y) < 0.8 && p.inventory.length < 4) {
          p.inventory.push(it.kind); this.items.splice(i, 1);
          this.emit({ t: 'notice', pid: p.id, text: 'Nhặt được ' + (DI_HOA[it.kind]?.name ?? '') + ' · nhấn ' + p.inventory.length + ' để luyện hóa' });
        }
      }
    }
  }

  private strike(x: number, y: number) {
    const delay = 0.9; let t = 0;
    this.emit({ t: 'strikeWarn', x, y, delay });
    this.addEffect({ update: (w) => {
      t += DT; if (t < delay) return;
      w.emit({ t: 'strike', x, y });
      for (const p of w.players.values()) if (Math.hypot(p.x - x, p.y - y) < 1.1) w.hurtPlayer(p, 38);
      w.forEnemiesIn(x, y, 1.4, en => w.damage(null, en, 80, 'loi'));
      return true;
    } });
  }

  private stepEnemies() {
    const alive = [...this.players.values()].filter(p => !p.dead);
    for (const en of this.enemies) {
      if (en.hp <= 0) continue;
      if (en.spawnT > 0) { en.spawnT -= DT; continue; }
      const def = ENEMIES[en.type]!;
      let vx = 0, vy = 0;
      if (en.stun > 0) en.stun -= DT;
      else {
        let tx = this.nexus.x, ty = this.nexus.y, targetP: Player | null = null, best = 4.5;
        for (const p of alive) { const d = Math.hypot(p.x - en.x, p.y - en.y); if (d < best) { best = d; targetP = p; } }
        if (targetP) { tx = targetP.x; ty = targetP.y; }
        const dx = tx - en.x, dy = ty - en.y, l = Math.hypot(dx, dy) || 1;
        const nd = Math.hypot(this.nexus.x - en.x, this.nexus.y - en.y);
        let spd = def.speed * (this.wave.n > 3 ? 1.1 : 1) * (en.elite ? 0.85 : 1);
        en.atkT -= DT;
        if (!targetP && nd < 1.3) { spd = 0; if (en.atkT <= 0) { en.atkT = 1; this.nexus.hp -= this.enemyDamage(en); } }
        if (targetP && best < def.radius + targetP.champ.radius + 0.15 && en.atkT <= 0) { en.atkT = 0.9; this.hurtPlayer(targetP, this.enemyDamage(en)); }
        vx = dx / l * spd; vy = dy / l * spd;
      }
      // tách nhau ra để không chồng lên một điểm
      for (const o of this.enemies) {
        if (o === en || o.hp <= 0) continue;
        const ox = en.x - o.x, oy = en.y - o.y, rr = def.radius + ENEMIES[o.type]!.radius;
        if (Math.abs(ox) > rr || Math.abs(oy) > rr) continue;
        const d2 = ox * ox + oy * oy; if (d2 < rr * rr && d2 > 1e-4) { const d = Math.sqrt(d2), f = (rr - d) / rr * 2.5; vx += ox / d * f; vy += oy / d * f; }
      }
      vx += en.kx; vy += en.ky; const decay = Math.pow(0.02, DT); en.kx *= decay; en.ky *= decay;
      en.x = clampX(en.x + vx * DT); en.y = clampY(en.y + vy * DT);
    }
    this.enemies = this.enemies.filter(e => e.hp > 0);
  }
  private enemyDamage(en: Enemy) { return ENEMIES[en.type]!.damage * (en.elite ? 2 : 1) * (1 + 0.08 * Math.max(0, this.wave.n - 3)); }

  // ---------- đợt quái ----------
  private stepWave() {
    const w = this.wave;
    if (w.state === 'break') { w.timer -= DT; if (w.timer <= 0) this.startWave(); return; }
    w.since += DT;
    if (w.queue.length) {
      w.spawnT -= DT;
      if (w.spawnT <= 0) {
        const grp = 1 + Math.floor(this.rng.next() * Math.min(4, 1 + w.n / 3));
        for (let i = 0; i < grp && w.queue.length; i++) this.spawnEnemy(w.queue.pop()!, w.n >= 7 && this.rng.next() < 0.06);
        w.spawnT = Math.max(0.35, 1.4 - w.n * 0.08);
      }
    } else if (this.enemies.length === 0 || w.since > 75) {
      w.state = 'break'; w.timer = this.enemies.length === 0 ? 6 : 2;
      if (w.n === 3 && !this.items.some(i => i.kind === 'vanlac') && [...this.players.values()].some(p => p.champ.mechanics.includes('di-hoa'))) this.dropDiHoa('vanlac');
    }
  }
  private startWave() {
    const w = this.wave; w.n++; w.state = 'spawn'; w.since = 0; w.spawnT = 0; w.queue = [];
    const count = Math.round((6 + w.n * 4) * (w.n >= 6 && w.n % 3 === 0 ? 1.8 : 1));
    for (let i = 0; i < count; i++) {
      const r = this.rng.next();
      w.queue.push(w.n <= 3 ? (r < 0.6 ? 'lang' : 'xa') : r < 0.3 ? 'lang' : r < 0.52 ? 'xa' : r < 0.75 ? 'thach' : 'buc');
    }
    this.emit({ t: 'wave', n: w.n });
  }
  spawnEnemy(type: string, elite = false) {
    const def = ENEMIES[type]!, r = this.rng.next(), side = Math.floor(this.rng.next() * 4);
    // Chưa có địa hình (map Tiled làm sau): tạm thời mọi loại xuất hiện ở mép bản đồ, thạch thú chui từ đất quanh trận nhãn.
    let x = side === 0 ? 1 : side === 1 ? MAP_W - 1 : r * MAP_W, y = side === 2 ? 1 : side === 3 ? MAP_H - 1 : r * MAP_H;
    let spawnT = 0, how: 'ground' | 'swim' | 'fly' | 'edge' = 'edge';
    if (def.movement === 'ground' && type === 'thach') { const a = r * Math.PI * 2, d = 10 + this.rng.next() * 7; x = clampX(this.nexus.x + Math.cos(a) * d); y = clampY(this.nexus.y + Math.sin(a) * d); spawnT = 1.2; how = 'ground'; }
    else if (def.movement === 'fly') how = 'fly';
    const scale = (1 + 0.22 * Math.max(0, this.wave.n - 3)) * (elite ? 3.2 : 1) * (1 + 0.6 * Math.max(0, this.players.size - 1));
    const en: Enemy = { id: this.nextId++, type, x, y, hp: def.hp * scale, max: def.hp * scale, kx: 0, ky: 0, stun: 0, atkT: 0, elite, spawnT };
    this.enemies.push(en); this.emit({ t: 'spawn', id: en.id, how });
    return en;
  }

  // ---------- công cụ thử ----------
  private debugCmd(p: Player, cmd: string) {
    if (cmd === 'xp') this.gainXp(p, xpNeed(p.level) - p.xp + 0.01);
    else if (cmd === 'realm' && p.realm < 9) { p.level = (p.realm + 1) * LEVELS_PER_REALM + 1; p.xp = 0; p.points += 3; this.recalc(p); p.hp = p.maxHp; this.emit({ t: 'realmUp', pid: p.id, realm: p.realm }); }
    else if (cmd === 'unlockAll') for (const k in p.skills) p.skills[k]!.unlocked = true;
    else if (cmd === 'wave') { if (this.wave.state === 'break') this.wave.timer = 0; else { this.wave.queue = []; this.wave.state = 'break'; this.wave.timer = 0; } }
    else if (cmd === 'stress') for (let i = 0; i < 250; i++) this.spawnEnemy(['lang', 'xa', 'thach', 'buc'][i % 4]!);
    else if (cmd === 'heal') { p.hp = p.maxHp; p.st = p.maxSt; p.qi = p.maxQi; for (const k in p.cds) p.cds[k] = 0; this.nexus.hp = this.nexus.max; }
    else if (cmd === 'diHoa') { const left = Object.keys(DI_HOA).find(k => !p.fxColors.includes(DI_HOA[k]!.color) && !p.inventory.includes(k) && !this.items.some(i => i.kind === k)); if (left) this.dropDiHoa(left, p); }
  }

  // ---------- tiện ích ----------
  forEnemiesIn(x: number, y: number, r: number, cb: (e: Enemy) => void) {
    for (const en of this.enemies) {
      if (en.hp <= 0 || en.spawnT > 0) continue;
      const rr = r + ENEMIES[en.type]!.radius, dx = en.x - x, dy = en.y - y;
      if (dx * dx + dy * dy <= rr * rr) cb(en);
    }
  }
  emit(e: FxEvent) { this.fx.push(e); }
  /** Lấy và xóa sự kiện hiệu ứng tích lũy từ lần gọi trước. */
  drainFx(): FxEvent[] { const f = this.fx; this.fx = []; return f; }
}

const clampX = (x: number) => Math.max(0.5, Math.min(MAP_W - 0.5, x));
const clampY = (y: number) => Math.max(0.5, Math.min(MAP_H - 0.5, y));
function knock(en: Enemy, x: number, y: number, f: number) { const dx = en.x - x, dy = en.y - y, l = Math.hypot(dx, dy) || 1; return { kx: dx / l * f, ky: dy / l * f }; }
export function segDist(px: number, py: number, ax: number, ay: number, bx: number, by: number) {
  const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy || 1, t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2));
  return Math.hypot(px - ax - dx * t, py - ay - dy * t);
}
