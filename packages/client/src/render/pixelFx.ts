import Phaser from 'phaser';
// pixelfx (MIT, github.com/patch-gg/pixelfx), bản copy trong src/vendor/pixelfx, commit ghi trong VERSION.
import { createFrame, clearFrame, createFx, composite, PAL } from '../vendor/pixelfx/core/index.js';

/** Một module hiệu ứng pixelfx: `meta` + `create(o)` hoặc `draw(p, t, o)`. */
export type FxModule = { meta: { duration?: number; loop?: boolean; size?: number[] } };
type Frame = ReturnType<typeof createFrame>;
type LiveFx = ReturnType<typeof createFx>;

export interface SpawnOpts {
  x: number; y: number;
  flip?: boolean; angle?: number; seed?: number; palette?: string[]; light?: number;
  /** Bỏ qua phần đầu hiệu ứng (giây), dùng khi sát thương đã xảy ra trước khung va chạm của hiệu ứng. */
  skip?: number;
  /** Chờ bao lâu (giây) mới bắt đầu. */
  delay?: number;
  /** Tự dừng (mờ dần) sau ngần này giây; dùng cho hiệu ứng lặp. */
  life?: number;
  /** Gọi mỗi khung với thời gian đã chạy (giây); trả về vị trí mới để hiệu ứng di chuyển. */
  move?: (t: number) => { x: number; y: number } | null;
  /** Hiệu ứng nhỏ, xuất hiện nhiều (trúng đòn): bị bỏ khi vượt giới hạn. */
  minor?: boolean;
  [k: string]: unknown;
}
interface Entry { fx: LiveFx; t: number; delay: number; life: number; move?: SpawnOpts['move']; minor: boolean }

const MAX_FX = 40, MAX_MINOR = 18, MARGIN = 48, STEP = 1 / 30;
let seedCounter = 1;

/**
 * Vẽ hiệu ứng pixelfx ở đúng độ phân giải pixel của thế giới (1 đơn vị = 1 pixel gốc, cùng lưới với sprite).
 * Mỗi khung: các hiệu ứng vẽ vào 2 frame (sau lưng nhân vật / trước mặt), rồi upload thành texture:
 * - back: màu + ánh sáng gộp chung, nằm dưới sprite.
 * - front color: blend thường; front light: blend ADD nên cộng sáng thật lên cảnh và bloom bắt được.
 * Không có hiệu ứng nào đang chạy thì ẩn ảnh và không upload.
 */
export class PixelFxLayer {
  private list: Entry[] = [];
  private back!: Frame; private front!: Frame;
  private texBack!: Phaser.Textures.CanvasTexture; private texColor!: Phaser.Textures.CanvasTexture; private texLight!: Phaser.Textures.CanvasTexture;
  private imgBack!: Phaser.GameObjects.Image; private imgColor!: Phaser.GameObjects.Image; private imgLight!: Phaser.GameObjects.Image;
  private bufBack!: ImageData; private bufLight!: ImageData;
  private w = 0; private h = 0;
  /** Thời gian CPU lần vẽ gần nhất: mô phỏng + vẽ hiệu ứng, và ghép + upload texture (ms). */
  lastMs = 0; lastUploadMs = 0;

  constructor(private scene: Phaser.Scene, depthBack: number, depthFront: number) {
    this.alloc(16, 16);
    const mk = (tex: Phaser.Textures.CanvasTexture, d: number) => scene.add.image(0, 0, tex).setOrigin(0).setDepth(d).setVisible(false);
    this.imgBack = mk(this.texBack, depthBack);
    this.imgColor = mk(this.texColor, depthFront);
    this.imgLight = mk(this.texLight, depthFront + 0.5).setBlendMode(Phaser.BlendModes.ADD);
  }

  get count() { return this.list.length; }

  spawn(mod: FxModule, o: SpawnOpts): LiveFx | null {
    const minor = !!o.minor;
    if (minor && this.list.filter(e => e.minor).length >= MAX_MINOR) return null;
    if (this.list.length >= MAX_FX) {
      const i = this.list.findIndex(e => e.minor); if (i < 0) return null; this.list.splice(i, 1);
    }
    const { skip = 0, delay = 0, life = Infinity, move, minor: _m, ...rest } = o;
    const fx = createFx(mod, { seed: seedCounter++ % 997, ...rest });
    if (skip > 0) fx.update(skip);
    this.list.push({ fx, t: 0, delay, life, move, minor });
    return fx;
  }

  /**
   * Hiệu ứng pixelfx được thiết kế ở 30 khung/giây (sprite sheet của thư viện cũng 30 fps), nên chỉ mô phỏng + vẽ + upload
   * 30 lần mỗi giây; khung ở giữa giữ nguyên texture cũ. Mô phỏng bên trong vẫn chia bước 120 Hz nên kết quả không đổi.
   */
  private acc = 0;
  update(dt: number) {
    this.acc += dt;
    if (this.acc < STEP) return;
    const step = Math.min(this.acc, 0.1); this.acc = this.acc % STEP;
    this.run(step);
  }

  private run(dt: number) {
    const t0 = performance.now();
    const cam = this.scene.cameras.main, v = cam.worldView;
    const w = Math.ceil(v.width) + MARGIN * 2, h = Math.ceil(v.height) + MARGIN * 2;
    if (w > this.w || h > this.h) this.realloc(Math.max(w, this.w), Math.max(h, this.h));
    const ox = Math.floor(v.x) - MARGIN, oy = Math.floor(v.y) - MARGIN;
    this.back.ox = this.front.ox = ox; this.back.oy = this.front.oy = oy;

    let drawn = 0;
    clearFrame(this.back); clearFrame(this.front);
    for (let i = this.list.length - 1; i >= 0; i--) {
      const e = this.list[i]!;
      if (e.delay > 0) { e.delay -= dt; continue; }
      e.t += dt; e.fx.update(dt);
      if (e.move) { const p = e.move(e.t); if (p) { e.fx.options.x = p.x; e.fx.options.y = p.y; } }
      if (e.t >= e.life) { e.fx.stop(); e.life = Infinity; }
      if (e.fx.done()) { this.list.splice(i, 1); continue; }
      e.fx.draw(this.back, 'back'); e.fx.draw(this.front, 'front'); drawn++;
    }
    const t1 = performance.now();
    const on = drawn > 0;
    this.imgBack.setVisible(on); this.imgColor.setVisible(on); this.imgLight.setVisible(on);
    if (on) {
      // back: màu + sáng gộp (trên nền trong suốt sáng thành màu có alpha)
      composite(this.back, this.bufBack.data, null);
      this.put(this.texBack, this.bufBack);
      // front color: Uint32 của pixelfx là RGBA little-endian, đọc thẳng thành byte
      this.put(this.texColor, new ImageData(new Uint8ClampedArray(this.front.color.buffer), this.w, this.h));
      // front light: chỉ có RGB; đặt alpha 255 ở pixel có sáng để blend ADD cộng đúng
      const L = this.front.light, out = new Uint32Array(this.bufLight.data.buffer);
      for (let i = 0; i < L.length; i++) { const l = L[i]! & 0xffffff; out[i] = l ? (l | 0xff000000) >>> 0 : 0; }
      this.put(this.texLight, this.bufLight);
      for (const img of [this.imgBack, this.imgColor, this.imgLight]) img.setPosition(ox, oy);
    }
    const t2 = performance.now();
    this.lastMs = t1 - t0; this.lastUploadMs = on ? t2 - t1 : 0;
  }

  private put(tex: Phaser.Textures.CanvasTexture, data: ImageData) { tex.context.putImageData(data, 0, 0); tex.refresh(); }

  private alloc(w: number, h: number) {
    this.w = w; this.h = h;
    this.back = createFrame(w, h); this.front = createFrame(w, h);
    this.bufBack = new ImageData(w, h); this.bufLight = new ImageData(w, h);
    const tm = this.scene.textures, mk = (k: string) => { if (tm.exists(k)) tm.remove(k); const t = tm.createCanvas(k, w, h)!; t.setFilter(Phaser.Textures.FilterMode.NEAREST); return t; };
    this.texBack = mk('pfx-back'); this.texColor = mk('pfx-color'); this.texLight = mk('pfx-light');
  }
  private realloc(w: number, h: number) {
    this.alloc(w, h);
    this.imgBack.setTexture('pfx-back'); this.imgColor.setTexture('pfx-color'); this.imgLight.setTexture('pfx-light');
  }

  destroy() { this.list = []; this.imgBack.destroy(); this.imgColor.destroy(); this.imgLight.destroy(); }
}

const hx = (c: string) => [parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)];
const toHex = (r: number[]) => '#' + r.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
/** Dải màu tối → màu gốc → trắng (n bước) dựng từ một màu, dùng cho màu dị hỏa và nguyên tố. */
export function rampFrom(color: string, n = 8): string[] {
  const c = hx(color), dark = [10, 8, 14], white = [255, 255, 250], mid = Math.floor(n * 0.55);
  return Array.from({ length: n }, (_, i) => {
    if (i <= mid) { const k = i / mid; return toHex(dark.map((d, j) => d + (c[j]! - d) * (0.25 + 0.75 * k))); }
    const k = (i - mid) / (n - 1 - mid); return toHex(c.map((v, j) => v + (white[j]! - v) * k));
  });
}
export { PAL };
