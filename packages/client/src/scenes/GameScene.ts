import Phaser from 'phaser';
import { CHAMPIONS, DI_HOA, ELEMENTS, MAP_H, MAP_W, Rng, tierOf, type InputEvent, type OrbSlot, type PlayerSnap, type Snapshot } from '@tutien/shared';
import { VIEW_HEIGHT, m2px, px2m, saveSettings, type Settings } from '../config';
import type { Session } from '../net/session';
import { ENEMY_FPS, ENEMY_FRAMES, buildTextures, faceIndex } from '../render/pixelArt';
import { FxRenderer } from '../render/fx';
import { Hud } from '../ui/hud';

const ADD = Phaser.BlendModes.ADD;
const hex = (c: string) => parseInt(c.slice(1), 16);
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

interface HeroView { spr: Phaser.GameObjects.Sprite; shadow: Phaser.GameObjects.Image; light: Phaser.GameObjects.Light | null; orbs: Phaser.GameObjects.Image[]; embers: Phaser.GameObjects.Particles.ParticleEmitter; ring: Phaser.GameObjects.Graphics; name: Phaser.GameObjects.Text; walkT: number }
interface EnemyView { spr: Phaser.GameObjects.Sprite; shadow: Phaser.GameObjects.Image; bar: Phaser.GameObjects.Graphics; animT: number; lastX: number; flip: boolean }

export class GameScene extends Phaser.Scene {
  private session!: Session;
  private settings!: Settings;
  private hud!: Hud;
  private fx!: FxRenderer;
  private heroes = new Map<string, HeroView>();
  private enemies = new Map<number, EnemyView>();
  private items = new Map<number, Phaser.GameObjects.Image>();
  private lit: Phaser.GameObjects.Components.Lighting[] = [];
  private filters: { grade?: Phaser.Filters.ColorMatrix; bloom?: Phaser.Filters.ParallelFilters; vignette?: Phaser.Filters.Vignette; tilt?: Phaser.Filters.Bokeh } = {};
  private keysHeld = new Set<string>();
  private lastMoveSent = { x: 0, y: 0, at: 0 };
  private lastDir = '0,0';
  private me: PlayerSnap | undefined;
  private perfAcc = 0;

  constructor() { super('game'); }
  init(data: { session: Session; settings: Settings }) { this.session = data.session; this.settings = data.settings; }

  create() {
    buildTextures(this);
    const W = m2px(MAP_W), H = m2px(MAP_H), cx = m2px(MAP_W / 2), cy = m2px(MAP_H / 2);
    this.lights.enable().setAmbientColor(0x6d7c86);
    const litAdd = <T extends Phaser.GameObjects.Components.Lighting>(o: T) => { this.lit.push(o); return o; };
    litAdd(this.add.tileSprite(0, 0, W, H, 'grass').setOrigin(0).setDepth(-10));
    litAdd(this.add.image(cx, cy, 'plaza').setDepth(-9));
    // cây, đèn lồng: trang trí tạm, chưa có va chạm (map Tiled làm sau)
    const rng = new Rng(42);
    for (let i = 0; i < 160; i++) {
      const x = rng.next() * W, y = rng.next() * H;
      if (Math.hypot(x - cx, y - cy) < m2px(11) || Math.abs(x - cx) < 24 || Math.abs(y - cy) < 24) continue;
      const t = litAdd(this.add.image(Math.round(x), Math.round(y), `tree-${(rng.next() * 3) | 0}`).setOrigin(0.5, 0.95).setDepth(y));
      this.add.image(t.x + 4, t.y, 'shadow').setDisplaySize(30, 11).setDepth(-5);
    }
    for (let k = 0; k < 8; k++) {
      const a = (k + 0.5) * Math.PI / 4, x = Math.round(cx + Math.cos(a) * m2px(7.6)), y = Math.round(cy + Math.sin(a) * m2px(7.6));
      litAdd(this.add.image(x, y, 'lantern').setOrigin(0.5, 1).setDepth(y));
      this.lights.addLight(x, y - 14, 110, 0xffc978, 1.6);
    }
    const crystal = litAdd(this.add.image(cx, cy - 6, 'crystal').setOrigin(0.5, 1).setDepth(cy));
    this.tweens.add({ targets: crystal, y: cy - 9, yoyo: true, repeat: -1, duration: 1400, ease: 'Sine.easeInOut' });
    this.lights.addLight(cx, cy - 16, 130, 0xe8d9a0, 1.6);
    this.add.particles(0, 0, 'glow', { x: { min: 0, max: W }, y: { min: 0, max: H }, lifespan: 6000, scale: { start: 0.05, end: 0.05 }, alpha: { start: 0, end: 0, ease: (t: number) => Math.sin(t * Math.PI) * 0.9 } as never, tint: 0xd9f27a, blendMode: ADD, frequency: 60, speedX: { min: -6, max: 6 }, speedY: { min: -6, max: 6 } }).setDepth(1e6 - 1);

    for (const o of this.lit) o.setLighting(this.settings.lighting);
    const cam = this.cameras.main;
    cam.setBounds(0, 0, W, H).setRoundPixels(true).setBackgroundColor('#0b1210');
    this.applyZoom(); this.scale.on('resize', () => this.applyZoom());
    this.setupFilters();

    this.fx = new FxRenderer(this, (id) => { const v = this.enemies.get(id); return v ? { x: v.spr.x, y: v.spr.y } : null; }, (pid) => this.heroes.get(pid)?.spr ?? null);
    this.hud = new Hud(this.settings, (ev) => this.session.send(ev), this.session.online, () => { saveSettings(this.settings); this.applySettings(); });
    this.setupInput();
  }

  private applyZoom() { this.cameras.main.setZoom(Math.max(1, Math.round(this.scale.height / VIEW_HEIGHT))); }

  private setupFilters() {
    const cam = this.cameras.main;
    const grade = cam.filters.internal.addColorMatrix();
    // kéo tông về xanh ngọc: giảm đỏ, tăng nhẹ lục và lam ở vùng tối
    grade.colorMatrix.set([0.9, 0, 0, 0, 0, 0, 1, 0.02, 0, 0.015, 0, 0.03, 0.97, 0, 0.025, 0, 0, 0, 1, 0]);
    const bloom = Phaser.Actions.AddEffectBloom(cam, { threshold: 0.62, blurRadius: 2, blurSteps: 4, blurQuality: 1, blendAmount: 0.55 })[0]!.parallelFilters;
    const vignette = cam.filters.external.addVignette(0.5, 0.5, 0.75, 0.55, 0x040a0a);
    const tilt = cam.filters.external.addTiltShift();
    this.filters = { grade, bloom, vignette, tilt };
    this.applySettings();
  }
  private applySettings() {
    const s = this.settings, f = this.filters;
    f.grade?.setActive(s.grade); f.bloom?.setActive(s.bloom); f.vignette?.setActive(s.vignette); f.tilt?.setActive(s.tiltShift);
    for (const o of this.lit) o.setLighting(s.lighting);
    for (const v of this.heroes.values()) if (v.light) v.light.setVisible(s.lighting);
    (document.getElementById('perf') as HTMLElement).hidden = !s.showPerf;
  }

  // ---------- input: chỉ gửi khi có thay đổi ----------
  private aimMeters() { const p = this.input.activePointer, w = this.cameras.main.getWorldPoint(p.x, p.y); return { x: px2m(w.x), y: px2m(w.y) }; }
  private setupInput() {
    this.input.mouse?.disableContextMenu();
    this.input.on('pointerdown', (p: Phaser.Input.Pointer) => { if (p.rightButtonDown() && this.settings.preset === 'mouse') this.sendMoveTo(true); });
    const kb = this.input.keyboard!;
    kb.on('keydown', (ev: KeyboardEvent) => {
      const c = ev.code;
      if (c === 'Escape') { if (this.hud.isModalOpen()) this.hud.closeAll(); else this.hud.toggle('settings'); return; }
      if (c === 'KeyT') { this.hud.toggle('tree'); return; }
      if (this.hud.isModalOpen() || ev.repeat) return;
      if (c === 'Space' || c === 'Semicolon') ev.preventDefault();
      this.keysHeld.add(c);
      const send = (e: InputEvent) => this.session.send(e), orb = (s: OrbSlot) => send({ t: 'orb', slot: s }), invoke = () => { const a = this.aimMeters(); send({ t: 'invoke', aimX: a.x, aimY: a.y }); };
      if (this.settings.preset === 'mouse') { if (c === 'KeyQ') orb('Q'); else if (c === 'KeyW') orb('W'); else if (c === 'KeyE') orb('E'); else if (c === 'KeyR') invoke(); }
      else { if (c === 'KeyJ') orb('Q'); else if (c === 'KeyK') orb('W'); else if (c === 'KeyL') orb('E'); else if (c === 'Semicolon' || c === 'Space') invoke(); this.sendDir(); }
      if (c === 'KeyB') send({ t: 'breakthrough' });
      else if (/^Digit[1-4]$/.test(c)) send({ t: 'useItem', slot: +c.slice(5) - 1 });
      else if (c === 'Backquote' && !this.session.online) document.getElementById('btnDebug')!.click();
    });
    kb.on('keyup', (ev: KeyboardEvent) => { this.keysHeld.delete(ev.code); if (this.settings.preset === 'keys') this.sendDir(); });
    this.game.events.on('blur', () => { this.keysHeld.clear(); if (this.settings.preset === 'keys') this.sendDir(); });
  }
  private sendMoveTo(force: boolean) {
    const a = this.aimMeters(), now = this.time.now, l = this.lastMoveSent;
    if (!force && (now - l.at < 90 || Math.hypot(a.x - l.x, a.y - l.y) < 0.5)) return;
    this.lastMoveSent = { x: a.x, y: a.y, at: now }; this.session.send({ t: 'moveTo', x: a.x, y: a.y });
  }
  private sendDir() {
    const k = this.keysHeld, x = (k.has('KeyD') ? 1 : 0) - (k.has('KeyA') ? 1 : 0), y = (k.has('KeyS') ? 1 : 0) - (k.has('KeyW') ? 1 : 0), key = x + ',' + y;
    if (key === this.lastDir) return; this.lastDir = key;
    this.session.send(x || y ? { t: 'moveDir', x, y } : { t: 'stop' });
  }

  // ---------- đồng bộ hình với snapshot ----------
  update(_t: number, delta: number) {
    const dt = delta / 1000;
    this.session.update(delta);
    if (this.settings.preset === 'mouse' && this.input.activePointer.rightButtonDown() && !this.hud.isModalOpen()) this.sendMoveTo(false);
    const { prev, curr, alpha } = this.session.frame();
    if (!curr) return;
    this.me = curr.players.find(p => p.id === this.session.myId);
    this.syncHeroes(prev, curr, alpha, dt);
    this.syncEnemies(prev, curr, alpha, dt);
    this.syncItems(curr);
    for (const e of this.session.drainFx()) { this.fx.play(e, this.session.myId); this.hud.onFx(e, this.me); }
    const mv = this.me && this.heroes.get(this.me.id);
    // camera bám vị trí thực (không làm tròn): roundPixels chỉ làm tròn theo pixel màn hình, nên cảnh trôi đều thay vì nhảy từng pixel gốc (= zoom pixel màn hình)
    if (mv) this.cameras.main.centerOn(mv.spr.x, mv.spr.y - 8);
    this.fx.update(dt);
    this.hud.update(curr, this.me, dt);
    this.perf(curr, dt);
  }

  private syncHeroes(prev: Snapshot | null, s: Snapshot, a: number, dt: number) {
    const seen = new Set<string>();
    for (const p of s.players) {
      seen.add(p.id);
      let v = this.heroes.get(p.id);
      if (!v) v = this.makeHero(p);
      const q = prev?.players.find(o => o.id === p.id), x = m2px(q ? lerp(q.x, p.x, a) : p.x), y = m2px(q ? lerp(q.y, p.y, a) : p.y);
      v.walkT = p.moving ? v.walkT + dt * (p.buffs.flight > 0 ? 1.6 : 1) : 0;
      const tier = tierOf(p.realm), step = p.moving ? Math.floor(v.walkT * 8) % 4 : 0;
      v.spr.setTexture(`hero-${tier}-${faceIndex(p.face)}-${step}`).setPosition(x, y).setDepth(y).setVisible(p.dead <= 0);
      v.shadow.setPosition(x, y).setVisible(p.dead <= 0);
      v.name.setPosition(x, y - 34).setVisible(p.id !== this.session.myId && p.dead <= 0);
      const fc = hex(p.fxColors[p.fxColors.length - 1]!);
      if (v.light) { v.light.setPosition(x, y - 10); v.light.setColor(fc); v.light.radius = p.buffs.damageUp > 0 ? 150 : 100 + p.realm * 6; }
      // 3 viên nguyên tố xoay trên đầu
      const champ = CHAMPIONS[p.champ]!;
      v.orbs.forEach((o, i) => { const slot = p.orbs[i]; o.setVisible(!!slot && p.dead <= 0); if (!slot) return; const an = this.time.now / 450 + i * Math.PI * 2 / 3; o.setPosition(x + Math.cos(an) * 9, y - 30 + Math.sin(an) * 3).setTint(hex(ELEMENTS[champ.orbs[slot].element].color)); });
      // hào quang theo cảnh giới
      v.embers.setPosition(x, y); v.embers.frequency = p.realm > 0 || p.buffs.damageUp > 0 ? Math.max(20, 140 - p.realm * 12) : -1;
      v.embers.particleTint = hex(p.fxColors[Math.floor(Math.random() * p.fxColors.length)]!);
      v.ring.clear();
      if (p.weak) { const col = p.weak.kind === 'tribulation' ? 0xc8b4ff : p.weak.kind === 'refine' ? 0x9fe8d0 : 0xf2e6c9; v.ring.lineStyle(1.2, col, 0.7); v.ring.strokeEllipse(x, y, 34, 20); v.ring.strokeEllipse(x, y, 22, 13); }
      if (p.casting) { v.ring.lineStyle(1, fc, 0.6); v.ring.strokeEllipse(x, y, 26 * (p.casting.t / p.casting.total) + 6, 16 * (p.casting.t / p.casting.total) + 4); }
    }
    for (const [id, v] of this.heroes) if (!seen.has(id)) { v.spr.destroy(); v.shadow.destroy(); v.orbs.forEach(o => o.destroy()); v.embers.destroy(); v.ring.destroy(); v.name.destroy(); if (v.light) this.lights.removeLight(v.light); this.heroes.delete(id); }
  }
  private makeHero(p: PlayerSnap): HeroView {
    const spr = this.add.sprite(0, 0, 'hero-0-0-0').setOrigin(11 / 22, 31 / 34);
    this.lit.push(spr); spr.setLighting(this.settings.lighting);
    const v: HeroView = {
      spr, shadow: this.add.image(0, 0, 'shadow').setDisplaySize(16, 7).setDepth(-4),
      light: this.lights.addLight(0, 0, 100, hex(CHAMPIONS[p.champ]!.baseFxColor), 1.4),
      orbs: [0, 1, 2].map(() => this.add.image(0, 0, 'glow').setBlendMode(ADD).setScale(0.13).setDepth(1e6)),
      embers: this.add.particles(0, 0, 'glow', { x: { min: -6, max: 6 }, speedY: { min: -40, max: -18 }, speedX: { min: -6, max: 6 }, lifespan: 700, scale: { start: 0.07, end: 0 }, alpha: { start: 0.8, end: 0 }, blendMode: ADD, frequency: -1 }).setDepth(1e6 - 2),
      ring: this.add.graphics().setBlendMode(ADD).setDepth(-3),
      name: this.add.text(0, 0, p.name, { fontFamily: 'Handjet', fontSize: '7px', color: '#efe4ca', stroke: '#120d12', strokeThickness: 2, resolution: 4 }).setOrigin(0.5).setDepth(1e6),
      walkT: 0,
    };
    this.heroes.set(p.id, v); return v;
  }

  private syncEnemies(prev: Snapshot | null, s: Snapshot, a: number, dt: number) {
    const prevMap = new Map(prev?.enemies.map(e => [e.id, e]));
    const seen = new Set<number>();
    for (const e of s.enemies) {
      seen.add(e.id);
      let v = this.enemies.get(e.id);
      if (!v) {
        const spr = this.add.sprite(0, 0, `en-${e.type}-0`).setOrigin(0.5, 26 / 30); this.lit.push(spr); spr.setLighting(this.settings.lighting);
        v = { spr, shadow: this.add.image(0, 0, 'shadow').setDepth(-4), bar: this.add.graphics().setDepth(1e6 - 3), animT: Math.random(), lastX: e.x, flip: false };
        v.shadow.setDisplaySize(e.type === 'buc' ? 8 : e.type === 'thach' ? 18 : 13, 5); this.enemies.set(e.id, v);
      }
      const q = prevMap.get(e.id), x = m2px(q ? lerp(q.x, e.x, a) : e.x), y = m2px(q ? lerp(q.y, e.y, a) : e.y);
      if (Math.abs(e.x - v.lastX) > 0.01) { v.flip = e.x < v.lastX; v.lastX = e.x; }
      v.animT += dt;
      const fr = Math.floor(v.animT * ENEMY_FPS[e.type]!) % ENEMY_FRAMES[e.type]!;
      v.spr.setTexture(`en-${e.type}-${fr}`).setFlipX(v.flip).setPosition(x, y).setDepth(y).setAlpha(e.spawnT > 0 ? 0.35 : 1).setScale(e.elite ? 1.35 : 1);
      v.shadow.setPosition(x, y);
      v.bar.clear();
      if (e.hp < e.max) { const w = 12, bx = x - w / 2, by = y - (e.type === 'buc' ? 22 : e.type === 'thach' ? 17 : 13); v.bar.fillStyle(0x0d0b10).fillRect(bx - 1, by - 1, w + 2, 3); v.bar.fillStyle(e.elite ? 0xe0b34a : 0xd4493b).fillRect(bx, by, Math.max(1, Math.round(w * e.hp / e.max)), 1); }
    }
    for (const [id, v] of this.enemies) if (!seen.has(id)) { v.spr.destroy(); v.shadow.destroy(); v.bar.destroy(); this.enemies.delete(id); }
  }

  private syncItems(s: Snapshot) {
    const seen = new Set<number>();
    for (const it of s.items) {
      seen.add(it.id);
      let g = this.items.get(it.id);
      if (!g) { const d = DI_HOA[it.kind]; g = this.add.image(m2px(it.x), m2px(it.y) - 6, 'glow').setBlendMode(ADD).setTint(hex(d?.color ?? '#ffffff')).setDepth(1e6 - 4); this.items.set(it.id, g); this.tweens.add({ targets: g, scale: { from: 0.3, to: 0.42 }, yoyo: true, repeat: -1, duration: 600 }); }
      // Dị hỏa chỉ champion có cơ chế 'di-hoa' nhặt được; người khác thấy mờ.
      const canPick = this.me ? CHAMPIONS[this.me.champ]!.mechanics.includes('di-hoa') : false;
      g.setAlpha(canPick ? 1 : 0.3);
    }
    for (const [id, g] of this.items) if (!seen.has(id)) { g.destroy(); this.items.delete(id); }
  }

  private perf(s: Snapshot, dt: number) {
    this.perfAcc -= dt; if (this.perfAcc > 0 || !this.settings.showPerf) return; this.perfAcc = 0.25;
    const el = document.getElementById('perf')!, mem = (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory;
    el.innerHTML = `FPS <b>${this.game.loop.actualFps.toFixed(0)}</b> · zoom <b>${this.cameras.main.zoom}×</b>\nQuái <b>${s.enemies.length}</b> · object <b>${this.children.length}</b>\nHiệu ứng pixel <b>${this.fx.px.count}</b> · vẽ <b>${this.fx.px.lastMs.toFixed(1)}</b> + upload <b>${this.fx.px.lastUploadMs.toFixed(1)} ms</b>\n${this.session.online ? 'Online' : 'Offline'} · tick <b>${s.tick}</b>\nBộ nhớ JS <b>${mem ? (mem.usedJSHeapSize / 1048576).toFixed(0) + ' MB' : 'không đo được'}</b>`;
  }
}
