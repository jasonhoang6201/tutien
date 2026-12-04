import Phaser from 'phaser';
import { CHAMPIONS, ELEMENTS, type FxEvent } from '@tutien/shared';
import { m2px } from '../config';

const ADD = Phaser.BlendModes.ADD;
const hex = (c: string) => parseInt(c.slice(1), 16);
const FX_DEPTH = 1e6;

/** Vẽ hiệu ứng từ FxEvent. Chỉ đọc dữ liệu sự kiện, không đổi trạng thái trận. */
export class FxRenderer {
  private texts = 0;
  constructor(private scene: Phaser.Scene, private enemyPos: (id: number) => { x: number; y: number } | null, private heroSprite: (pid: string) => Phaser.GameObjects.Sprite | null) {}

  // ---------- khối dựng hình dùng chung ----------
  burst(x: number, y: number, n: number, tint: number | number[], o: { speed?: number; life?: number; scale?: number; tex?: string; gravityY?: number; angle?: { min: number; max: number }; alpha?: number } = {}) {
    const life = o.life ?? 500;
    const em = this.scene.add.particles(x, y, o.tex ?? 'glow', {
      speed: { min: (o.speed ?? 120) * 0.3, max: o.speed ?? 120 }, lifespan: { min: life * 0.6, max: life },
      scale: { start: o.scale ?? 0.18, end: 0 }, alpha: { start: o.alpha ?? 0.9, end: 0 }, tint, blendMode: ADD,
      gravityY: o.gravityY ?? 0, angle: o.angle ?? { min: 0, max: 360 }, emitting: false,
    }).setDepth(FX_DEPTH);
    em.explode(n);
    this.scene.time.delayedCall(life + 50, () => em.destroy());
  }
  ring(x: number, y: number, r: number, color: number, ms: number, width = 3, squash = 0.6) {
    const g = this.scene.add.graphics().setBlendMode(ADD).setDepth(FX_DEPTH);
    this.scene.tweens.addCounter({ from: 0, to: 1, duration: ms, ease: 'Quad.easeOut',
      onUpdate: (tw) => { const p = tw.getValue() ?? 0, rr = r * (0.25 + 0.75 * p), a = 1 - p; g.clear();
        g.lineStyle(width * 3, color, a * 0.25); g.strokeEllipse(x, y, rr * 2, rr * 2 * squash);
        g.lineStyle(width, color, a); g.strokeEllipse(x, y, rr * 2, rr * 2 * squash); },
      onComplete: () => g.destroy() });
  }
  flash(x: number, y: number, radius: number, color: number, intensity: number, ms: number) {
    const L = this.scene.lights; if (!L.active) return;
    const light = L.addLight(x, y, radius, color, intensity);
    this.scene.tweens.add({ targets: light, intensity: 0, duration: ms, onComplete: () => L.removeLight(light) });
  }
  glowAt(x: number, y: number, scale: number, color: number, ms: number, alpha = 1) {
    const s = this.scene.add.image(x, y, 'glow').setBlendMode(ADD).setDepth(FX_DEPTH).setTint(color).setScale(scale).setAlpha(alpha);
    this.scene.tweens.add({ targets: s, alpha: 0, scale: scale * 1.4, duration: ms, onComplete: () => s.destroy() });
  }
  bolt(x1: number, y1: number, x2: number, y2: number, color: number, ms: number, amp = 7) {
    const g = this.scene.add.graphics().setBlendMode(ADD).setDepth(FX_DEPTH);
    let t = 0; const draw = () => {
      g.clear(); const len = Math.hypot(x2 - x1, y2 - y1) || 1, n = Math.max(2, Math.round(len / 7)), nx = -(y2 - y1) / len, ny = (x2 - x1) / len, a = 1 - t / ms;
      const pts: Phaser.Math.Vector2[] = [new Phaser.Math.Vector2(x1, y1)];
      for (let i = 1; i < n; i++) { const k = i / n, off = (Math.random() - 0.5) * amp * 2 * Math.sin(k * Math.PI); pts.push(new Phaser.Math.Vector2(x1 + (x2 - x1) * k + nx * off, y1 + (y2 - y1) * k + ny * off)); }
      pts.push(new Phaser.Math.Vector2(x2, y2));
      g.lineStyle(5, color, a * 0.3); g.strokePoints(pts); g.lineStyle(2, color, a); g.strokePoints(pts); g.lineStyle(1, 0xffffff, a); g.strokePoints(pts);
    };
    draw();
    const ev = this.scene.time.addEvent({ delay: 45, loop: true, callback: () => { t += 45; if (t >= ms) { ev.remove(); g.destroy(); } else draw(); } });
  }
  text(x: number, y: number, s: string, color: string, size = 7) {
    if (this.texts > 120) return; this.texts++;
    const t = this.scene.add.text(x, y, s, { fontFamily: 'Handjet', fontSize: `${size}px`, fontStyle: '700', color, stroke: '#120d12', strokeThickness: 2, resolution: 4 })
      .setOrigin(0.5).setDepth(FX_DEPTH + 1);
    this.scene.tweens.add({ targets: t, y: y - 14, alpha: { from: 1, to: 0 }, duration: 900, ease: 'Cubic.easeOut', onComplete: () => { t.destroy(); this.texts--; } });
  }

  // ---------- xử lý sự kiện ----------
  play(e: FxEvent, myId: string | null) {
    switch (e.t) {
      case 'skill': return this.skill(e);
      case 'hit': {
        const col = e.mult > 1 ? '#ffe08a' : e.mult < 1 ? '#9a948c' : ELEMENTS[e.element].color;
        return this.text(m2px(e.x) + (Math.random() - 0.5) * 6, m2px(e.y) - 14, e.dmg + (e.mult > 1 ? ' khắc' : e.mult < 1 ? ' kháng' : ''), col, e.mult > 1 ? 8 : 7);
      }
      case 'kill': return this.burst(m2px(e.x), m2px(e.y) - 4, 10, [0xffd9a0, 0x8b7a62], { speed: 60, life: 450, scale: 0.12 });
      case 'khiLoan': this.burst(m2px(e.x), m2px(e.y) - 20, 18, 0x6d6670, { speed: 40, life: 800, scale: 0.25, alpha: 0.6 }); return this.text(m2px(e.x), m2px(e.y) - 32, 'Khí loạn', '#b9b2a8', 8);
      case 'levelUp': { const s = this.heroSprite(e.pid); if (s) { this.ring(s.x, s.y - 2, 26, 0x8ff0c8, 500); this.text(s.x, s.y - 36, 'Lên cấp ' + e.level, '#8ff0c8', 8); } return; }
      case 'realmUp': {
        const s = this.heroSprite(e.pid); if (!s) return;
        this.burst(s.x, s.y - 4, 90, [0xff6a2b, 0xfff4d6], { speed: 160, life: 1100, scale: 0.22, angle: { min: 240, max: 300 } });
        this.ring(s.x, s.y - 2, 64, 0xff6a2b, 700, 5); this.ring(s.x, s.y - 2, 40, 0xfff3d0, 500, 3);
        this.flash(s.x, s.y, 260, 0xfff0c8, 3, 1200); if (e.pid === myId) this.scene.cameras.main.shake(250, 0.006); return;
      }
      case 'strikeWarn': {
        const x = m2px(e.x), y = m2px(e.y), g = this.scene.add.graphics().setBlendMode(ADD).setDepth(FX_DEPTH);
        this.scene.tweens.addCounter({ from: 0, to: 1, duration: e.delay * 1000, onUpdate: (tw) => { const p = tw.getValue() ?? 0; g.clear(); g.lineStyle(1.5, 0xc8b4ff, 0.25 + 0.6 * p); g.strokeEllipse(x, y, 36, 22); g.lineStyle(1.5, 0xe6dcff, 0.7); g.strokeEllipse(x, y, 36 * (1 - p), 22 * (1 - p)); }, onComplete: () => g.destroy() });
        return;
      }
      case 'strike': { const x = m2px(e.x), y = m2px(e.y); this.bolt(x, y - 150, x, y - 2, 0xc8b4ff, 250, 10); this.burst(x, y, 24, 0xe6dcff, { speed: 120, life: 350, scale: 0.1 }); this.flash(x, y, 120, 0xc8b4ff, 2, 300); this.scene.cameras.main.shake(120, 0.003); return; }
      case 'bolt': {
        const from = { x: m2px(e.x), y: m2px(e.y) - 12 }, col = hex(e.color), orb = this.scene.add.image(from.x, from.y, 'glow').setBlendMode(ADD).setTint(col).setScale(0.22).setDepth(FX_DEPTH);
        let tt = 0; const ev = this.scene.time.addEvent({ delay: 16, loop: true, callback: () => {
          tt += 16; const p = this.enemyPos(e.target); if (!p || tt > 1500) { ev.remove(); orb.destroy(); return; }
          const dx = p.x - orb.x, dy = p.y - 6 - orb.y, d = Math.hypot(dx, dy);
          if (d < 4) { ev.remove(); orb.destroy(); this.burst(p.x, p.y - 6, 6, col, { speed: 50, life: 250, scale: 0.1 }); return; }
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
    const x = m2px(e.x), y = m2px(e.y) - 6, ax = m2px(e.ax), ay = m2px(e.ay) - 6, cols = e.colors.map(hex), fc = cols[cols.length - 1]!;
    const sz = 1 + 0.2 * e.tier, el = hex(ELEMENTS[def.element].color), cam = this.scene.cameras.main;
    const fx = def.effect;
    switch (fx.kind) {
      case 'nova': for (let i = 0; i < fx.pulses; i++) this.scene.time.delayedCall(i * fx.interval * 1000, () => {
        const s = this.heroSprite(e.pid), hx = s?.x ?? x, hy = (s?.y ?? y) - 3, r = m2px(fx.radius + i * 0.5) * sz;
        this.ring(hx, hy, r, el, 380, 3); this.burst(hx, hy, 14, [0xffe7b0, el], { speed: 110, life: 320, scale: 0.1 }); this.flash(hx, hy, r * 2, 0xffe2a0, 1.5, 250); cam.shake(90, 0.002 + i * 0.001);
      }); return;
      case 'wave': {
        const dist = Math.hypot(ax - x, ay - y), ms = dist / m2px(fx.speed) * 1000, dx = (ax - x) / (dist || 1), dy = (ay - y) / (dist || 1);
        const em = this.scene.add.particles(x, y, 'glow', { speed: { min: 20, max: 70 }, lifespan: { min: 250, max: 450 }, scale: { start: 0.2, end: 0 }, alpha: { start: 0.9, end: 0 }, tint: cols.concat([0xfff1c2]), blendMode: ADD, frequency: 8, quantity: 4,
          emitZone: { type: 'random', source: new Phaser.Geom.Line(-dy * 12, dx * 12, dy * 12, -dx * 12), quantity: 4 } as Phaser.Types.GameObjects.Particles.EmitZoneData }).setDepth(FX_DEPTH);
        const light = this.scene.lights.active ? this.scene.lights.addLight(x, y, 90 * sz, fc, 2) : null;
        this.scene.tweens.add({ targets: em, x: ax, y: ay, scale: 1 + dist / 60, duration: ms, onUpdate: () => { if (light) light.setPosition(em.x, em.y); },
          onComplete: () => { em.stop(); if (light) this.scene.lights.removeLight(light); this.scene.time.delayedCall(500, () => em.destroy()); } });
        cam.shake(80, 0.002); return;
      }
      case 'dash': this.bolt(x, y - 2, ax, ay - 2, el, 320, 7); this.bolt(x, y, ax, ay, 0xdcd0ff, 200, 4); this.burst((x + ax) / 2, (y + ay) / 2, 20, [el, 0xffffff], { speed: 120, life: 300, scale: 0.08 }); this.flash((x + ax) / 2, (y + ay) / 2, 120, el, 1.5, 300); return;
      case 'pull': { const ang = Math.atan2(ay - y, ax - x); for (let i = 0; i < 40; i++) { const a = ang + (Math.random() - 0.5) * 1.24, r = Math.hypot(ax - x, ay - y) * (0.4 + Math.random() * 0.6), px = x + Math.cos(a) * r, py = y + Math.sin(a) * r, p = this.scene.add.image(px, py, 'glow').setBlendMode(ADD).setTint(el).setScale(0.1).setDepth(FX_DEPTH); this.scene.tweens.add({ targets: p, x, y, alpha: 0, duration: 380, onComplete: () => p.destroy() }); } this.ring(x, y, 20, el, 300); return; }
      case 'sweep': { const r = m2px(fx.radius) * sz, a0 = Math.atan2(ay - y, ax - x) - 2.6, g = this.scene.add.graphics().setBlendMode(ADD).setDepth(FX_DEPTH);
        this.scene.tweens.addCounter({ from: 0, to: 1, duration: 420, onUpdate: (tw) => { const v = tw.getValue() ?? 0, p = Math.min(1, v / 0.55), a1 = a0 + p * 5.2, al = 1 - v; g.clear(); g.lineStyle(9, 0xc23b2a, al * 0.5); g.beginPath(); g.arc(x, y, r * 0.85, Math.max(a0, a1 - 1.6), a1); g.strokePath(); g.lineStyle(3.5, fc, al); g.beginPath(); g.arc(x, y, r * 0.85, Math.max(a0, a1 - 1.2), a1); g.strokePath(); }, onComplete: () => g.destroy() });
        this.scene.time.delayedCall(120, () => cam.shake(140, 0.004)); return; }
      case 'lotus': return this.lotus(x, y - 8, ax, ay, cols, sz, fx.speed, fx.radius);
      case 'seal': { const r = m2px(fx.radius) * sz, g = this.scene.add.graphics().setBlendMode(ADD).setDepth(FX_DEPTH);
        this.scene.tweens.addCounter({ from: 0, to: 1, duration: fx.delay * 1000, onUpdate: (tw) => { const p = tw.getValue() ?? 0; g.clear(); g.lineStyle(1.5, 0xf2e6c9, p); g.strokeEllipse(ax, ay, r * 2, r * 1.2); g.strokeEllipse(ax, ay, r * 0.9, r * 0.54); const rot = p * 2.2; for (let k = 0; k < 2; k++) { const pts = [0, 1, 2, 3].map(i => { const an = rot + k * Math.PI / 4 + i * Math.PI / 2; return new Phaser.Math.Vector2(ax + Math.cos(an) * r * 0.75, ay + Math.sin(an) * r * 0.45); }); g.strokePoints(pts, true); } },
          onComplete: () => { g.destroy(); this.ring(ax, ay, r * 1.3, 0xf2e6c9, 500, 4); this.ring(ax, ay, r * 0.9, 0xffd27a, 400, 3); this.burst(ax, ay, 40, 0xfff0c8, { speed: 140, life: 500, scale: 0.12 });
            const pil = this.scene.add.image(ax, ay - 70, 'soft').setBlendMode(ADD).setTint(0xfff3d0).setDisplaySize(r * 1.1, 160).setDepth(FX_DEPTH);
            this.scene.tweens.add({ targets: pil, alpha: 0, displayWidth: r * 0.4, duration: 500, onComplete: () => pil.destroy() }); this.flash(ax, ay, r * 4, 0xfff3d0, 3, 500); cam.shake(200, 0.006); } });
        return; }
      case 'push': { const dist = Math.hypot(ax - x, ay - y), ms = dist / m2px(fx.speed) * 1000, rad = m2px(fx.radius) * sz, ang = Math.atan2(ay - y, ax - x);
        const palm = this.scene.add.container(x, y).setDepth(FX_DEPTH); const parts: Phaser.GameObjects.Image[] = [this.scene.add.image(0, 0, 'soft').setDisplaySize(rad * 1.6, rad * 1.5)];
        for (let i = 0; i < 4; i++) parts.push(this.scene.add.image(rad * 0.95, (i - 1.5) * rad * 0.36, 'soft').setDisplaySize(rad * 0.85, rad * 0.28));
        parts.push(this.scene.add.image(rad * 0.2, -rad * 0.8, 'soft').setDisplaySize(rad * 0.75, rad * 0.26).setRotation(-0.9));
        for (const p of parts) p.setBlendMode(ADD).setTint(0xffe9b0).setAlpha(0.6); palm.add(parts).setRotation(ang);
        this.scene.tweens.add({ targets: palm, x: ax, y: ay, duration: ms, onComplete: () => this.scene.tweens.add({ targets: palm, alpha: 0, duration: 250, onComplete: () => palm.destroy() }) });
        cam.shake(150, 0.003); return; }
      case 'buff': {
        if (fx.buff === 'damageUp') { this.burst(x, y + 4, 60, cols.concat([0xfff1c2]), { speed: 150, life: 900, scale: 0.2, angle: { min: 250, max: 290 } }); this.ring(x, y, 40, fc, 500, 4); cam.flash(120, 255, 140, 60, false); }
        else { this.ring(x, y - 4, 30, 0x9b6bd6, 400, 3); this.burst(x, y - 6, 30, 0x9b6bd6, { speed: 90, life: 500, scale: 0.15 }); }
        return;
      }
    }
  }

  private lotus(x: number, y: number, tx: number, ty: number, cols: number[], sz: number, speedM: number, radiusM: number) {
    const n = cols.length, dist = Math.hypot(tx - x, ty - y), ms = dist / m2px(speedM) * 1000;
    const flower = this.scene.add.container(x, y).setDepth(FX_DEPTH);
    for (let L = n - 1; L >= 0; L--) for (let i = 0; i < 8; i++) {
      const an = i * Math.PI / 4 + L * 0.2, len = 9 + L * 4;
      flower.add(this.scene.add.image(Math.cos(an) * len * 0.55, Math.sin(an) * len * 0.55 * 0.7, 'petal').setBlendMode(ADD).setTint(cols[L]!).setAlpha(0.42 + 0.08 * (n - L)).setRotation(an).setDisplaySize(len * 1.1, 3.4 + L * 1.1));
    }
    flower.add(this.scene.add.image(0, 0, 'glow').setBlendMode(ADD).setTint(cols[0]!).setScale(0.5));
    flower.setScale(0.3 * (1 + 0.15 * n));
    const light = this.scene.lights.active ? this.scene.lights.addLight(x, y, 100, cols[0]!, 2.5) : null;
    this.scene.tweens.add({ targets: flower, scale: 1 + 0.15 * n, angle: 360, duration: ms, ease: 'Sine.easeIn' });
    this.scene.tweens.addCounter({ from: 0, to: 1, duration: ms, onUpdate: (tw) => { const p = tw.getValue() ?? 0; flower.x = x + (tx - x) * p; flower.y = y + (ty - y) * p - Math.sin(p * Math.PI) * 22; light?.setPosition(flower.x, flower.y); },
      onComplete: () => {
        if (light) this.scene.lights.removeLight(light);
        this.scene.tweens.add({ targets: flower, alpha: 0, scale: flower.scale * 2, duration: 600, onComplete: () => flower.destroy() });
        const r = m2px(radiusM) * sz * (1 + 0.12 * (n - 1));
        cols.forEach((c, i) => this.scene.time.delayedCall(i * 80, () => { this.ring(tx, ty, r * (1 - i * 0.1), c, 600, 5); this.burst(tx, ty, 36 / n + 8, c, { speed: 190 + i * 30, life: 700, scale: 0.16 }); }));
        this.burst(tx, ty, 60, cols, { tex: 'spark', speed: 260, life: 450, scale: 0.8 });
        this.burst(tx, ty, 26, cols, { speed: 140, life: 1000, scale: 0.22, angle: { min: 240, max: 300 } });
        this.flash(tx, ty, r * 3.2, cols[0]!, 4, 900); this.scene.cameras.main.shake(300, 0.01);
      } });
  }
}

