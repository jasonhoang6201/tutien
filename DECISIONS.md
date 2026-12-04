# DECISIONS & LỖI QUAN TRỌNG

Ghi các quyết định đã chốt và lỗi critical đã gặp + cách fix. Chi tiết đầy đủ: [docs/02-thiet-ke-v1.md](docs/02-thiet-ke-v1.md).

## Quyết định đã chốt

### 2026-12-04 (vòng 1)
- Làm Tiêu Viêm trước. Champion là data (nguyên tố, skill, cảnh giới, art theo lớp); thêm champion mới không sửa code lõi.
- Web, co-op 1-4 người, chỉ dùng dịch vụ free. Phi thương mại. Chỉ tiếng Việt, tên skill theo bản dịch nguyên tác.
- Hosting: Cloudflare Durable Objects (1 DO = 1 phòng) + Supabase (tài khoản, dữ liệu). Lý do: lựa chọn free duy nhất không cần thẻ, không ngủ, chạy được logic server.
- Engine: Phaser 4 + TypeScript. Lý do: DO chạy JS/TS, logic trận viết một lần dùng chung cho client và server.
- Netcode: client gửi event (nhấn/nhả phím, click), không stream mỗi tick. Client prediction cho nhân vật của mình.
- Đồ họa 2.5D góc 3/4. Render lai: cảnh pixel ở độ phân giải thấp rồi phóng to, skill/ánh sáng/hạt ở độ phân giải màn hình. Ánh sáng, bloom, sương có nút tắt.
- Skill: 10 tổ hợp không thứ tự. Nhấn R thi triển ngay, trừ thể lực + mana. Một số skill có thời gian niệm, giảm theo cảnh giới. Phải lĩnh ngộ trong skill tree mới dùng được.
- 2 thanh tài nguyên: thể lực và mana (tên mana theo truyện).
- Level 1-30, 10 cảnh giới × 3 level, reset mỗi map. Hướng roguelike 3 tầng/map.
- Tấn thăng / luyện hóa dị hỏa = trạng thái suy yếu: đi chậm, nhận thêm sát thương, không skill, vẫn đánh thường. Không có thất bại.
- Dị hỏa chỉ Tiêu Viêm nhặt được; người khác thấy mờ.
- Fog of war khám phá chung cả đội; tầm nhìn cố định; cắm mắt theo cooldown.
- Đánh thường tự động. 2 bộ phím: chuột phải + QWER, hoặc WASD + JKL + `;`. Camera khóa.
- Hết máu: bò chờ đồng đội cứu, quá thời gian thì chết và hồi sinh sau X giây.
- Shop + tiền rơi từ quái. Champion biết luyện đan có lô đỉnh trong túi đồ.
- Quái: đi bộ / bơi / bay / chui đất; ngũ hành khắc chế; 3 đợt đầu dễ.
- Nhân vật 8 hướng; tấn thăng đổi tóc, áo, hào quang.
- UI: font Grenze (tiêu đề) + Handjet (số, chữ nhỏ), cả hai có tiếng Việt. Áp dụng quy tắc anti-slop.

### 2026-12-04 (vòng 3)
- Mục tiêu đồ họa: giống The Lamp Keeper (pixel độ phân giải cao, cây/cỏ chi tiết, sương, tia nắng, bloom, mờ trên dưới màn hình). Làm art sau, khi gameplay đã chạy.
- Điều kiện để thay art sau mà không sửa logic: logic dùng đơn vị thế giới (mét), không dùng pixel; mỗi sprite khai báo anchor chân + hitbox trong data; render tách lớp (nền, vật thể sắp theo y, FX, hậu kỳ).

### 2026-12-04 (vòng 4) · Chốt engine: Phaser 4 + TypeScript (bỏ phương án Godot)
- Đồ họa kiểu Lamp Keeper làm được bằng Phaser 4: ánh sáng + normal map + cone light, filter có sẵn Blur, TiltShift (mờ trên dưới), Glow, Vignette, ColorMatrix (chỉnh màu), bloom qua `Phaser.Actions.AddEffectBloom()`. Phần còn lại là asset, engine nào cũng như nhau.
- Server làm chủ trên Durable Object, dùng chung code logic với client: host thoát thì trận vẫn chạy.
- Tải ~1-2 MB + asset, không vướng giới hạn 25 MiB/file của Cloudflare.
- Toàn bộ là code chạy trên trình duyệt: Claude tự chạy, chụp màn hình, đo FPS sau mỗi thay đổi. Godot cần editor GUI và export mới kiểm tra được.
- Bù cho việc không có editor: map dùng Tiled (miễn phí); làm trang debug chỉnh thông số hiệu ứng bằng thanh trượt.

### 2026-12-04 (vòng 5) · Hiệu ứng skill chuyển sang pixel (pixelfx)
- Bỏ kiểu hiệu ứng mượt ở độ phân giải màn hình (quyết định "render lai" vòng 1). Hiệu ứng skill vẽ ở pixel gốc bằng thư viện pixelfx (MIT), cùng lưới với sprite. Ánh sáng của hiệu ứng blend ADD lên cảnh; bloom, chỉnh màu, vignette vẫn giữ.
- Chạy code hiệu ứng trực tiếp (không xuất sprite sheet) vì nhiều skill có vị trí, hướng, màu đổi theo trận (đạn bay theo hướng ngắm, màu dị hỏa).
- Skill mới chưa có hiệu ứng khớp thì tự làm theo quy trình của pixelfx, đặt trong `fx/tutien/`. Quy tắc đầy đủ: [docs/04-hieu-ung-skill.md](docs/04-hieu-ung-skill.md).
- Camera bám vị trí thực của nhân vật (không làm tròn theo pixel gốc); `roundPixels` làm tròn theo pixel màn hình.

## Đang chờ duyệt (xem docs/02)
- Hệ căn nguyên Q/W/E = nguyên tố + tài nguyên + chỉ số; bảng khắc chế ngũ hành có thêm Lôi.
- Bấm sai tổ hợp = Khí loạn (khóa 1,2 giây, không mất tài nguyên).
- Gán 10 tổ hợp cho skill Tiêu Viêm.
- Danh sách quái và boss.
- Thưởng khi qua lôi kiếp không trúng sét.
- Level giữ nguyên qua 3 tầng hay reset từng tầng.

## Ràng buộc kỹ thuật đã biết
- Durable Objects free: 100k request/ngày, tin WebSocket gửi vào tính 20:1, tin gửi ra miễn phí, 13.000 GB-s/ngày. Vượt thì báo lỗi, không tính tiền.
- Durable Objects không chạy được Godot headless.
- Font pixel trên Google Fonts có tiếng Việt: VT323, Tiny5, Handjet. Pixelify Sans, Silkscreen, Jersey 10 KHÔNG có dấu tiếng Việt.

## Lỗi đã gặp
- 2026-12-04 · Demo đen màn hình, lỗi `drawImage ... width or height of 0`. Nguyên nhân: trang khởi động khi khung trình duyệt đang ẩn, `innerWidth = 0` nên canvas phân giải thấp có kích thước 0. Fix: chặn kích thước tối thiểu trong `resize()`. Áp dụng cho bản Phaser: không tạo render target khi viewport bằng 0, chờ sự kiện resize.
- 2026-12-04 · Vụ nổ skill lớn bị cháy trắng. Nguyên nhân: hơn 150 sprite phát sáng vẽ bằng blend cộng (`lighter`), lõi sprite pha trắng 65%, nên cộng dồn ra trắng. Fix: lõi pha trắng 45%, alpha hạt ×0,6, bán kính glow của hạt ×0,55, bớt số hạt, dùng tia (`kind:1`) thay cho đốm tròn. Quy tắc cho bản chính: skill càng lớn càng phải giữ màu bằng cách giới hạn tổng độ sáng cộng dồn (cap số hạt glow trong một vùng), không chỉ tăng số hạt.
- 2026-12-04 · Hiệu ứng tự thêm nguồn sáng trong `update()` bị gọi 2 lần mỗi khung (một lần ở update, một lần ở render), làm skill gây sát thương 2 lần. Fix: danh sách nguồn sáng xóa và dựng lại ở đầu `update()`, render chỉ đọc. Quy tắc: logic (sát thương, spawn) chỉ nằm trong update; render không được gọi hàm có side effect. Bản online càng cần điều này vì server chỉ chạy update.
- 2026-12-04 · Sân đá sáng và xám trung tính làm cảnh trông rời rạc so với cỏ tối. Nguyên nhân: mỗi vật liệu có bảng màu riêng, không cùng tông. Quy tắc: mọi asset dùng chung một tông chủ đạo (xanh ngọc), độ sáng mặt nền thấp hơn nhân vật; chỉ nguồn sáng được dùng màu ấm.
- 2026-12-04 · Tool `mcp__phaser-game-agent__generate_*` cần credit trả phí; balance 0 thì báo lỗi `no access`.
- 2026-12-04 · Wrangler 4.171 yêu cầu Node ≥ 22.12; máy mặc định Node 20.19. Fix: `.nvmrc` = 24, chạy `nvm use 24` trước mọi lệnh npm.
- 2026-12-04 · Dev server khởi động qua `.claude/launch.json` (bash -lc) bị macOS chặn đọc thư mục Desktop (`getcwd: Operation not permitted`). Fix: chạy Vite/wrangler từ terminal, launch.json chỉ trỏ URL.
- 2026-12-04 · **Chưa fix:** snapshot JSON 15,6 KB khi có 173 quái → ~150 KB/s mỗi người ở 10 lần/giây. Trước khi chơi online thật phải: mã hóa nhị phân, chỉ gửi quái trong tầm nhìn (fog), gửi delta.
- 2026-12-04 · Hiệu ứng pixel cháy trắng màn hình. Nguyên nhân: `light` của pixelfx (0,8–1) + nguồn sáng Phaser intensity 3–4 + bloom cộng dồn. Fix: `light` 0,35–0,6, `flash` ≤ 1,5. Quy tắc ghi trong docs/04 mục 2.
- 2026-12-04 · Lớp hiệu ứng pixel tốn 18 ms/khung khi 16 hiệu ứng lớn chạy cùng lúc. Fix: chỉ mô phỏng + vẽ + upload 30 lần/giây (tốc độ thiết kế của pixelfx), giới hạn 40 hiệu ứng, 18 hiệu ứng `minor`.
- Ghi chú đo đạc: ảnh chụp từ khung trình duyệt ẩn không cập nhật canvas; muốn xem khung hình phải chạy `update()` thủ công rồi xuất `canvas.toDataURL()`.
