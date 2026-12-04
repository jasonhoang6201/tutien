# PROGRESS

## 2026-12-04 · vòng 1: research
- Research engine (Godot 4 web, Phaser 4, PixiJS), giới hạn free của Cloudflare Durable Objects, ngân sách hiệu năng.
- Kết quả + câu hỏi: [docs/01-research-va-cau-hoi.md](docs/01-research-va-cau-hoi.md)

## 2026-12-04 · vòng 2: chốt thiết kế + demo concept
- Ghi câu trả lời và đề xuất mới: [docs/02-thiet-ke-v1.md](docs/02-thiet-ke-v1.md). Quyết định đã chốt: [DECISIONS.md](DECISIONS.md).
- Đọc bộ quy tắc anti-slop, chọn font Grenze + Handjet (đã kiểm tra có bộ ký tự tiếng Việt).
- Demo: [demo/index.html](demo/index.html), mở thẳng bằng Chrome, không cần server. Một file, Canvas 2D (bản chính sẽ dùng Phaser 4).
  - Render lai (cảnh pixel 270p phóng to + skill/ánh sáng ở độ phân giải màn hình) và chế độ pixel thuần, chuyển trong Cài đặt.
  - Bật/tắt ánh sáng động, phát sáng + sương, fog of war, mật độ hạt; thanh trượt thời điểm trong ngày.
  - 2 bộ phím (chuột phải + QWER / WASD + JKL;).
  - 10 skill Tiêu Viêm theo bảng ở docs/02; Khí loạn khi bấm tổ hợp chưa lĩnh ngộ; thời gian niệm giảm theo cảnh giới.
  - Level 1-30, bình cảnh, tấn thăng ngồi thiền / lôi kiếp (sét có vòng báo trước), ngoại hình đổi theo 4 bậc cảnh giới.
  - 3 dị hỏa nhặt → luyện hóa → Phật Nộ Hỏa Liên thêm tầng cánh sen theo màu.
  - Quái: sói (rừng), rắn (bơi từ sông), thạch thú (chui đất, có vết nứt báo trước), dơi (bay). Khắc chế ngũ hành hiện chữ "khắc"/"kháng".
  - Cắm mắt (F), minimap, skill tree (T), công cụ thử nhanh (`).
- Đã kiểm tra trong trình duyệt: không lỗi console; các skill gây sát thương đúng; lôi kiếp, chế độ pixel thuần chạy.
- Đo CPU (máy dev, canvas 2048×1536): update 0,4 ms + render 2,6 ms mỗi khung khi có ~100-250 quái và ~800 hạt. **Chưa đo** thời gian GPU và FPS thật trên màn hình lớn; xem overlay FPS góc trái khi mở bằng Chrome.

## 2026-12-04 · vòng 3: đồ họa theo mức The Lamp Keeper
- Phân tích Lamp Keeper: Godot web (~25 MB tải), host trên Cloudflare Workers, sprite vẽ sẵn bằng AI. Chi tiết: [docs/03-art-va-do-hoa.md](docs/03-art-va-do-hoa.md).
- Demo thêm: bảng màu xanh ngọc thống nhất, chỉnh màu soft-light, viền tối màn hình, bóng mây trôi, sương 2 lớp, tia nắng, bloom quanh nguồn sáng, cỏ đung đưa, bóng mềm, viền tối 1 px cho sprite (có cache). Nút tắt mới: "Chỉnh màu, viền tối".
- Thử tool sinh sprite bằng AI trong phiên: bị từ chối vì dịch vụ trả phí, tài khoản chưa có credit.
- Đã kiểm tra: không lỗi console, đã xuất khung hình ra ảnh để xem.

## 2026-12-04 · vòng 4: dựng project Phaser 4
- Monorepo npm workspaces: `packages/shared`, `packages/client`, `packages/server`. Hướng dẫn chạy: [README.md](README.md).
- `shared`: đơn vị mét, data Tiêu Viêm (10 skill ghép từ 9 khối hiệu ứng), 4 loại quái, dị hỏa, `World` chạy 20 tick/giây (input dạng event, Khí loạn, niệm, bình cảnh, ngồi thiền, lôi kiếp, luyện hóa, đánh thường tự động, đợt quái, scale máu quái theo số người), snapshot.
- `client`: Phaser 4.2.1 + Vite 8. Sprite pixel (lọc NEAREST) + hiệu ứng mượt (LINEAR), ánh sáng động, filter: chỉnh màu (ColorMatrix), bloom (`AddEffectBloom`), viền tối (Vignette), tilt-shift; đều tắt được trong Cài đặt. HUD DOM giữ thiết kế của demo. 2 bộ phím. Chế độ offline có bảng "Thử nhanh".
- `server`: Worker + Durable Object `Room` (SQLite, gói free). Server làm chủ, 20 tick/giây, gửi trạng thái 10 lần/giây, tối đa 4 người/phòng, phòng trống thì dừng vòng lặp.
- Đã kiểm tra:
  - `npm run typecheck` qua cả 3 package; build client 1,43 MB (380 KB gzip).
  - Mô phỏng không đồ họa 90 giây: đủ 10 skill, 0,38 ms/tick.
  - Trình duyệt offline: 110 FPS ở 1440×900, không lỗi console.
  - `wrangler dev` + 2 client WebSocket: cùng phòng, ~10 snapshot/giây, di chuyển và skill đồng bộ, lệnh debug bị server chặn.
- Chưa làm: map Tiled + va chạm địa hình + sông/rừng, fog of war, cắm mắt, bò chờ cứu, shop/đan dược, roguelike 3 tầng, snapshot nhị phân, đăng nhập Supabase, deploy thật (cần bạn đăng nhập Cloudflare).

## Việc tiếp theo
1. Duyệt các mục [CHỜ DUYỆT] trong docs/02 (hệ căn nguyên, Khí loạn, bảng skill, quái, level qua 3 tầng).
2. Map: vẽ bằng Tiled (sông, rừng, nhiều trận nhãn), thêm va chạm + đường đi cho quái đi bộ / bơi / bay.
3. Fog of war + cắm mắt (server chỉ gửi quái trong tầm nhìn), kèm snapshot nhị phân.
4. Bò chờ cứu, shop, luyện đan, roguelike 3 tầng.
5. Art theo docs/03 (bạn sinh ảnh, mình viết script xử lý).
6. Deploy lên Cloudflare khi bạn đăng nhập.
