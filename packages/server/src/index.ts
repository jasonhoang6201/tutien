import { DurableObject } from 'cloudflare:workers';
import { SIM_HZ, World, snapshot, type ClientMsg, type FxEvent, type ServerMsg } from '@tutien/shared';

export interface Env { ROOM: DurableObjectNamespace<Room>; ASSETS: Fetcher }

/** /ws/<tên phòng> → Durable Object của phòng đó. Còn lại là file tĩnh của client. */
export default {
  async fetch(req: Request, env: Env): Promise<Response> {
    const url = new URL(req.url);
    const m = url.pathname.match(/^\/ws\/([\w-]{1,40})$/);
    if (m) {
      if (req.headers.get('Upgrade') !== 'websocket') return new Response('Cần WebSocket', { status: 426 });
      return env.ROOM.get(env.ROOM.idFromName(m[1]!)).fetch(req);
    }
    return env.ASSETS.fetch(req);
  },
} satisfies ExportedHandler<Env>;

const MAX_PLAYERS = 4;
/** Gửi trạng thái mỗi 2 tick (10 lần/giây) để giảm băng thông; logic vẫn chạy 20 tick/giây. */
const SEND_EVERY = 2;

/**
 * Một phòng = một trận. Server làm chủ: chạy World 20 tick/giây, nhận input dạng event,
 * gửi snapshot + sự kiện hiệu ứng cho mọi người. Phòng trống thì dừng vòng lặp
 * để không bị tính thời gian chạy.
 */
export class Room extends DurableObject<Env> {
  private world = new World(Date.now() & 0xffff);
  private sockets = new Map<WebSocket, string>();
  private loop: ReturnType<typeof setInterval> | null = null;
  private fxBuf: FxEvent[] = [];
  private nextPid = 1;

  async fetch(_req: Request): Promise<Response> {
    if (this.sockets.size >= MAX_PLAYERS) return new Response('Phòng đã đủ 4 người', { status: 409 });
    const pair = new WebSocketPair(), [client, server] = [pair[0], pair[1]];
    server.accept();
    server.addEventListener('message', (ev) => this.onMessage(server, ev.data));
    server.addEventListener('close', () => this.onClose(server));
    server.addEventListener('error', () => this.onClose(server));
    return new Response(null, { status: 101, webSocket: client });
  }

  private onMessage(ws: WebSocket, data: string | ArrayBuffer) {
    let msg: ClientMsg;
    try { msg = JSON.parse(typeof data === 'string' ? data : new TextDecoder().decode(data)); } catch { return; }
    if (msg.m === 'join') {
      if (this.sockets.has(ws)) return;
      if (this.world.gameOver || this.sockets.size === 0) this.world = new World(Date.now() & 0xffff);
      const pid = 'p' + this.nextPid++;
      this.sockets.set(ws, pid);
      this.world.addPlayer(pid, String(msg.name).slice(0, 20), String(msg.champ));
      this.sendTo(ws, { m: 'welcome', you: pid, hz: SIM_HZ });
      this.ensureLoop();
    } else if (msg.m === 'input') {
      const pid = this.sockets.get(ws); if (pid) this.world.applyInput(pid, msg.ev);
    }
  }

  private onClose(ws: WebSocket) {
    const pid = this.sockets.get(ws); if (!pid) return;
    this.sockets.delete(ws); this.world.removePlayer(pid);
    if (this.sockets.size === 0 && this.loop) { clearInterval(this.loop); this.loop = null; }
  }

  private ensureLoop() {
    if (this.loop) return;
    this.loop = setInterval(() => {
      this.world.step();
      this.fxBuf.push(...this.world.drainFx());
      if (this.world.tick % SEND_EVERY !== 0) return;
      const msg = JSON.stringify({ m: 'state', s: snapshot(this.world), fx: this.fxBuf } satisfies ServerMsg);
      this.fxBuf = [];
      for (const ws of this.sockets.keys()) { try { ws.send(msg); } catch { this.onClose(ws); } }
    }, 1000 / SIM_HZ);
  }

  private sendTo(ws: WebSocket, m: ServerMsg) { try { ws.send(JSON.stringify(m)); } catch { /* socket đã đóng */ } }
}
