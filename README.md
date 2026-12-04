# Tu Tiên Thủ Trận

Game co-op thủ thành trên web, champion lấy từ truyện tu tiên. Phaser 4 + TypeScript, server chạy trên Cloudflare Durable Objects.

## Chạy trên máy

Cần Node 24 (wrangler yêu cầu Node ≥ 22.12). Máy này đã có Node 24 qua nvm.

```bash
nvm use 24
```

```bash
npm install
```

Chơi offline (trận chạy trong trình duyệt, có bảng "Thử nhanh"), mở http://127.0.0.1:5173:

```bash
npm run dev
```

Thử multiplayer local (build client rồi chạy Worker + Durable Object), mở http://127.0.0.1:8787/?room=thu&name=A ở 2 tab với tên khác nhau:

```bash
npm run dev:server
```

Kiểm tra kiểu:

```bash
npm run typecheck
```

## Deploy lên Cloudflare (free)

Lần đầu cần đăng nhập Cloudflare (`npx wrangler login` trong `packages/server`). Sau đó:

```bash
npm run deploy
```

Link chơi: `https://tutien.<tài-khoản>.workers.dev/?room=<tên phòng>&name=<tên>`.

## Cấu trúc

```
packages/
  shared/   logic trận dùng chung client + server: đơn vị mét, data champion/quái, World (20 tick/giây), snapshot
  client/   Phaser 4: vẽ, input, hiệu ứng skill, HUD (DOM)
  server/   Worker: /ws/<phòng> → Durable Object Room (server làm chủ); còn lại phục vụ file client đã build
demo/       bản demo Canvas 2D ban đầu (concept, không phát triển tiếp)
docs/       research, thiết kế, art
```

### Thêm champion mới

1. Tạo `packages/shared/src/data/champions/<ten>.ts` theo mẫu `tieuViem.ts`: 3 căn nguyên Q/W/E, cảnh giới, 10 skill ghép từ các khối hiệu ứng (`nova`, `wave`, `dash`, `lotus`, `seal`, `pull`, `sweep`, `push`, `buff`).
2. Đăng ký trong `packages/shared/src/data/champions/index.ts`.
3. Thêm sprite (texture key `hero-<bậc>-<hướng>-<khung>`) trong `packages/client/src/render/pixelArt.ts`.

Hiệu ứng hình của skill: theo quy tắc trong [docs/04-hieu-ung-skill.md](docs/04-hieu-ung-skill.md) (pixelfx, thư mục `fx/tutien/` cho hiệu ứng tự làm).

Khối hiệu ứng mới: thêm một kiểu vào `SkillEffect` (`types.ts`), xử lý logic trong `World.fire()`, xử lý hình trong `FxRenderer.skill()`.
