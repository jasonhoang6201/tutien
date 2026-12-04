import Phaser from 'phaser';
import { CHAMPIONS, ELEMENTS, type FxEvent } from '@tutien/shared';
import { m2px } from '../config';
import { PAL, PixelFxLayer, rampFrom, type FxModule } from './pixelFx';
import * as groundSlam from '../vendor/pixelfx/fx/impacts/ground-slam.js';
import * as hitSpark from '../vendor/pixelfx/fx/impacts/hit-spark.js';
import * as heavyCleave from '../vendor/pixelfx/fx/melee/heavy-cleave.js';
import * as fireball from '../vendor/pixelfx/fx/fire/fireball.js';
import * as fireTornado from '../vendor/pixelfx/fx/fire/fire-tornado.js';
import * as implosion from '../vendor/pixelfx/fx/explosions/implosion.js';
import * as plasmaExplosion from '../vendor/pixelfx/fx/explosions/plasma-explosion.js';
import * as featherBurst from '../vendor/pixelfx/fx/holy/feather-burst.js';
import * as smite from '../vendor/pixelfx/fx/holy/smite.js';
import * as holyPillar from '../vendor/pixelfx/fx/holy/holy-pillar.js';
import * as plasmaShot from '../vendor/pixelfx/fx/projectiles/plasma-shot.js';
import * as lightningStrike from '../vendor/pixelfx/fx/lightning/lightning-strike.js';
import * as zapHit from '../vendor/pixelfx/fx/lightning/zap-hit.js';
import * as poof from '../vendor/pixelfx/fx/spawn/poof.js';

const ADD = Phaser.BlendModes.ADD;
const hex = (c: string) => parseInt(c.slice(1), 16);
const FX_DEPTH = 1e6;
const M = (m: unknown) => m as FxModule;
/** Màu đá/bụi của mảnh vỡ, kéo về tông xanh ngọc của map. */
const STONE = '#3c4f52';
/** Thời điểm va chạm bên trong hiệu ứng (giây), lấy từ hằng số trong file hiệu ứng. */
const CLEAVE_HIT = 0.335, SMITE_HIT = 0.54, STRIKE_HIT = 0.76;
const LOI_PAL = PAL.arcane, THE_PAL = ['#2a1712', '#5e2c1c', '#a4502a', '#d89a4a', '#f0cf7a', '#fff0b4', '#ffffff'];

/** Vẽ hiệu ứng từ FxEvent. Chỉ đọc dữ liệu sự kiện, không đổi trạng thái trận. */
export class FxRenderer {
  private texts = 0;
  readonly px: PixelFxLayer;
  constructor(private scene: Phaser.Scene, private enemyPos: (id: number) => { x: number; y: number } | null, private heroSprite: (pid: string) => Phaser.GameObjects.Sprite | null) {
    this.px = new PixelFxLayer(scene, -2, FX_DEPTH);
  }

  update(dt: number) { this.px.update(dt); }

  /** Nguồn sáng động (chiếu lên sprite có lighting), tắt dần. */
  flash(x: number, y: number, radius: number, color: number, intensity: number, ms: number) {
    const L = this.scene.lights; if (!L.active) return;
    const light = L.addLight(x, y, radius, color, intensity);
    this.scene.tweens.add({ targets: light, intensity: 0, duration: ms, onComplete: () => L.removeLight(light) });
  }
  text(x: number, y: number, s: string, color: string, size = 7) {
    if (this.texts > 120) return; this.texts++;
    const t = this.scene.add.text(x, y, s, { fontFamily: 'Handjet', fontSize: `${size}px`, fontStyle: '700', color, stroke: '#120d12', strokeThickness: 2, resolution: 4 })
      .setOrigin(0.5).setDepth(FX_DEPTH + 1);
    this.scene.tweens.add({ targets: t, y: y - 14, alpha: { from: 1, to: 0 }, duration: 900, ease: 'Cubic.easeOut', onComplete: () => { t.destroy(); this.texts--; } });
  }

  // ---------- xử lý sự kiện ----------
  play(e: FxEvent, myId: string | null) {
    const px = this.px, cam = this.scene.cameras.main;
    switch (e.t) {
      case 'skill': return this.skill(e);
      case 'hit': {
        const x = m2px(e.x), y = m2px(e.y), el = ELEMENTS[e.element].color;
        px.spawn(M(hitSpark), { x, y, height: 7, aim: Math.random() * 0.6 - 0.3, flip: Math.random() < 0.5, palette: e.mult > 1 ? PAL.volt : rampFrom(el, 7), light: 0.6, minor: true });
        const col = e.mult > 1 ? '#ffe08a' : e.mult < 1 ? '#9a948c' : el;
        return this.text(x + (Math.random() - 0.5) * 6, y - 14, e.dmg + (e.mult > 1 ? ' khắc' : e.mult < 1 ? ' kháng' : ''), col, e.mult > 1 ? 8 : 7);
      }
      case 'kill': px.spawn(M(poof), { x: m2px(e.x), y: m2px(e.y), palette: PAL.smoke.slice(2), minor: true }); return;
      case 'khiLoan': px.spawn(M(poof), { x: m2px(e.x), y: m2px(e.y) - 14, palette: PAL.smoke.slice(1) }); return this.text(m2px(e.x), m2px(e.y) - 32, 'Khí loạn', '#b9b2a8', 8);
      case 'levelUp': { const s = this.heroSprite(e.pid); if (s) { px.spawn(M(featherBurst), { x: s.x, y: s.y - 10, palette: PAL.heal.slice(1, 7), light: 0.6 }); this.text(s.x, s.y - 36, 'Lên cấp ' + e.level, '#8ff0c8', 8); } return; }
      case 'realmUp': {
        const s = this.heroSprite(e.pid); if (!s) return;
        px.spawn(M(holyPillar), { x: s.x, y: s.y, palette: PAL.fire, light: 0.5 });
        px.spawn(M(groundSlam), { x: s.x, y: s.y, palette: PAL.fire.slice(1), stone: STONE, delay: 0.9, reach: 90, light: 0.35 });
        this.flash(s.x, s.y, 200, 0xfff0c8, 1.5, 1600); if (e.pid === myId) this.scene.time.delayedCall(900, () => cam.shake(250, 0.006)); return;
      }
      case 'strikeWarn': {
        // sét lôi kiếp: hiệu ứng có vòng báo trước, nhát sét đầu rơi ở STRIKE_HIT; canh cho trùng thời điểm server gây sát thương
        const d = e.delay;
        px.spawn(M(lightningStrike), { x: m2px(e.x), y: m2px(e.y), palette: PAL.arcane, stone: STONE, delay: Math.max(0, d - STRIKE_HIT), skip: Math.max(0, STRIKE_HIT - d) });
        return;
      }
      case 'strike': { this.flash(m2px(e.x), m2px(e.y), 140, 0xc8b4ff, 2.5, 400); cam.shake(140, 0.004); return; }
      case 'bolt': {
        // đánh thường: viên lửa nhỏ bay theo mục tiêu
        const from = { x: m2px(e.x), y: m2px(e.y) - 12 }, col = hex(e.color), orb = this.scene.add.image(from.x, from.y, 'glow').setBlendMode(ADD).setTint(col).setScale(0.16).setDepth(FX_DEPTH);
        let tt = 0; const ev = this.scene.time.addEvent({ delay: 16, loop: true, callback: () => {
          tt += 16; const p = this.enemyPos(e.target); if (!p || tt > 1500) { ev.remove(); orb.destroy(); return; }
          const dx = p.x - orb.x, dy = p.y - 6 - orb.y, d = Math.hypot(dx, dy);
          if (d < 4) { ev.remove(); orb.destroy(); return; }
          const s = Math.min(d, 14 * 16 * 0.016); orb.x += dx / d * s; orb.y += dy / d * s;
        } });
        return;
      }
      case 'notice': case 'wave': case 'spawn': return; // HUD xử lý
    }
  }

  private skill(e: Extract<FxEvent, { t: 'skill' }>) {
    const champ = Object.values(CHAMPIONS).find(c => c.skills.some(s => s.combo === e.combo));
    const def = champ?.skills.find(s => s.combo === e.combo); if (!def) return;
    const px = this.px, cam = this.scene.cameras.main;
    const x = m2px(e.x), y = m2px(e.y), ax = m2px(e.ax), ay = m2px(e.ay), fc = e.colors[e.colors.length - 1]!;
    const sz = 1 + 0.2 * e.tier, ang = Math.atan2(ay - y, ax - x), left = ax < x;
    const heroAt = () => { const s = this.heroSprite(e.pid); return s ? { x: s.x, y: s.y } : null; };
    const fx = def.effect;
    switch (fx.kind) {
      case 'nova': {
        // Bát Cực Băng: một cú dậm đất, các nhịp sau chỉ rung + sáng
        px.spawn(M(groundSlam), { x, y, palette: THE_PAL, stone: STONE, reach: m2px(fx.radius + fx.pulses * 0.5) * sz * 1.4, light: 0.35 });
        for (let i = 0; i < fx.pulses; i++) this.scene.time.delayedCall(i * fx.interval * 1000, () => { const h = heroAt() ?? { x, y }; this.flash(h.x, h.y, 90, 0xffe2a0, 0.7, 220); cam.shake(90, 0.002 + i * 0.001); });
        return;
      }
      case 'wave': {
        // Diễm Phân Phệ Lãng Xích: quả lửa lớn lao theo hướng ngắm, to dần
        const dist = Math.hypot(ax - x, ay - y), T = dist / m2px(fx.speed);
        px.spawn(M(fireball), { x, y: y - 8, angle: ang, palette: e.colors.length > 1 ? rampFrom(e.colors[0]!, 9) : PAL.fire.concat('#ffffff'), radius: Math.round(5 * sz),
          life: T, move: (t) => { const k = Math.min(1, t / T); return { x: x + (ax - x) * k, y: y - 8 + (ay - y) * k }; } });
        this.flash(x, y, 90 * sz, hex(fc), 2, T * 1000);
        cam.shake(80, 0.002); return;
      }
      case 'dash': {
        // Tam Thiên Lôi Động: chớp ở điểm đi và điểm đến
        px.spawn(M(zapHit), { x, y: y - 10, palette: LOI_PAL, flip: !left, light: 0.45 });
        px.spawn(M(zapHit), { x: ax, y: ay - 10, palette: LOI_PAL, flip: left, delay: 0.05, light: 0.45 });
        this.flash(ax, ay, 80, hex(ELEMENTS.loi.color), 0.8, 250); return;
      }
      case 'pull': px.spawn(M(implosion), { x, y: y - 10, palette: THE_PAL, light: 0.7 }); cam.shake(80, 0.002); return;
      case 'sweep': {
        // Huyền Trọng Xích: nhát chém nặng xuống đất; sát thương đã tính ngay khi phát, nên bỏ qua phần giơ thước
        px.spawn(M(heavyCleave), { x, y, flip: left, palette: PAL.ember.concat('#ffffff'), stone: STONE, skip: CLEAVE_HIT - 0.04 });
        this.scene.time.delayedCall(40, () => cam.shake(140, 0.004)); return;
      }
      case 'lotus': return this.lotus(x, y, ax, ay, e.colors, sz, fx.speed, fx.radius);
      case 'seal': {
        // Đế Ấn Quyết: dấu ấn đánh dấu rồi một cột sáng giáng xuống, canh để cú giáng trùng thời điểm gây sát thương
        px.spawn(M(smite), { x: ax, y: ay, palette: PAL.holy, stone: STONE, light: 0.5, delay: Math.max(0, fx.delay - SMITE_HIT), skip: Math.max(0, SMITE_HIT - fx.delay) });
        this.scene.time.delayedCall(fx.delay * 1000, () => { this.flash(ax, ay, m2px(fx.radius) * 2.5, 0xfff3d0, 1.2, 450); cam.shake(200, 0.006); });
        return;
      }
      case 'push': {
        // Đại Thiên Tạo Hóa Chưởng: khối chưởng lực bay chậm theo hướng ngắm
        const dist = Math.hypot(ax - x, ay - y), T = dist / m2px(fx.speed);
        px.spawn(M(plasmaShot), { x, y: y - 10, angle: ang, palette: PAL.arcane, size: Math.round(5 * sz), light: 0.6,
          life: T, move: (t) => { const k = Math.min(1, t / T); return { x: x + (ax - x) * k, y: y - 10 + (ay - y) * k }; } });
        cam.shake(150, 0.003); return;
      }
      case 'buff': {
        if (fx.buff === 'damageUp') {
          px.spawn(M(fireTornado), { x, y, palette: e.colors.length > 1 ? rampFrom(fc, 9) : PAL.fire.concat('#ffffff'), height: 56, life: 0.9, move: () => heroAt() });
          cam.flash(120, 255, 140, 60, false);
        } else px.spawn(M(featherBurst), { x, y: y - 12, palette: PAL.arcane.slice(1, 7), glow: '#e6d0ff' });
        return;
      }
    }
  }

  /** Phật Nộ Hỏa Liên: quả cầu lửa nhiều màu bay vòng cung rồi nổ, mỗi màu dị hỏa thêm một lớp nổ. */
  private lotus(x: number, y: number, tx: number, ty: number, cols: string[], sz: number, speedM: number, radiusM: number) {
    const n = cols.length, dist = Math.hypot(tx - x, ty - y), T = dist / m2px(speedM), px = this.px;
    px.spawn(M(fireball), { x, y: y - 14, angle: Math.atan2(ty - y, tx - x), palette: rampFrom(cols[0]!, 9), radius: Math.round(6 + n), life: T,
      move: (t) => { const k = Math.min(1, t / T); return { x: x + (tx - x) * k, y: y - 14 + (ty - y) * k - Math.sin(k * Math.PI) * 22 }; } });
    this.scene.time.delayedCall(T * 1000, () => {
      cols.forEach((c, i) => px.spawn(M(plasmaExplosion), { x: tx, y: ty - 10, palette: rampFrom(c, 7), accent: rampFrom(cols[(i + 1) % n]!, 5), delay: i * 0.08, light: 0.45 }));
      px.spawn(M(groundSlam), { x: tx, y: ty, palette: rampFrom(cols[0]!, 7), stone: STONE, reach: m2px(radiusM) * sz * 1.3, light: 0.35 });
      this.flash(tx, ty, m2px(radiusM) * sz * 2, hex(cols[0]!), 1.4, 800); this.scene.cameras.main.shake(300, 0.01);
    });
  }
}
