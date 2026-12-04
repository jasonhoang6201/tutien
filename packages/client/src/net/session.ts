import { DT, World, snapshot, type ClientMsg, type FxEvent, type InputEvent, type ServerMsg, type Snapshot } from '@tutien/shared';

/** Nguồn trạng thái trận cho scene: offline (World chạy trong trình duyệt) hoặc online (Durable Object). */
export interface Session {
  readonly online: boolean;
  myId: string | null;
  send(ev: InputEvent): void;
  /** Gọi mỗi khung hình. */
  update(deltaMs: number): void;
  /** prev, curr và hệ số nội suy 0..1 giữa hai snapshot. */
  frame(): { prev: Snapshot | null; curr: Snapshot | null; alpha: number };
  drainFx(): FxEvent[];
}

export class LocalSession implements Session {
  readonly online = false;
  myId: string | null = 'local';
  readonly world = new World(Date.now() & 0xffff);
  private acc = 0;
  private prev: Snapshot | null = null;
  private curr: Snapshot;
  private fx: FxEvent[] = [];
  constructor(name: string, champ: string) {
    this.world.debug = true;
    this.world.addPlayer('local', name, champ);
    this.curr = snapshot(this.world);
  }
  send(ev: InputEvent) { this.world.applyInput('local', ev); }
  update(deltaMs: number) {
    this.acc += Math.min(deltaMs, 250) / 1000;
    while (this.acc >= DT) {
      this.acc -= DT; this.world.step();
      this.prev = this.curr; this.curr = snapshot(this.world);
      this.fx.push(...this.world.drainFx());
    }
  }
  frame() { return { prev: this.prev, curr: this.curr, alpha: this.acc / DT }; }
  drainFx() { const f = this.fx; this.fx = []; return f; }
}

export class RemoteSession implements Session {
  readonly online = true;
  myId: string | null = null;
  private ws: WebSocket;
  private snaps: { s: Snapshot; at: number }[] = [];
  private fx: FxEvent[] = [];
  /** Vẽ trễ 150 ms (server gửi 10 lần/giây) để luôn có 2 mốc nội suy. */
  private readonly delayMs = 150;
  status: 'connecting' | 'open' | 'closed' = 'connecting';
  constructor(room: string, name: string, champ: string) {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    this.ws = new WebSocket(`${proto}://${location.host}/ws/${encodeURIComponent(room)}`);
    this.ws.onopen = () => { this.status = 'open'; this.raw({ m: 'join', name, champ }); };
    this.ws.onclose = () => { this.status = 'closed'; };
    this.ws.onmessage = (e) => {
      const msg = JSON.parse(e.data as string) as ServerMsg;
      if (msg.m === 'welcome') this.myId = msg.you;
      else { this.snaps.push({ s: msg.s, at: performance.now() }); if (this.snaps.length > 30) this.snaps.shift(); this.fx.push(...msg.fx); }
    };
  }
  private raw(m: ClientMsg) { if (this.ws.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(m)); }
  send(ev: InputEvent) { this.raw({ m: 'input', ev }); }
  update() { /* trạng thái đến từ server */ }
  frame() {
    const n = this.snaps.length;
    if (n === 0) return { prev: null, curr: null, alpha: 0 };
    const t = performance.now() - this.delayMs;
    for (let i = n - 1; i > 0; i--) {
      const a = this.snaps[i - 1]!, b = this.snaps[i]!;
      if (a.at <= t) return { prev: a.s, curr: b.s, alpha: Math.min(1, (t - a.at) / Math.max(1, b.at - a.at)) };
    }
    return { prev: null, curr: this.snaps[n - 1]!.s, alpha: 1 };
  }
  drainFx() { const f = this.fx; this.fx = []; return f; }
}
