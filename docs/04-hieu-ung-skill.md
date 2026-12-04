# Quy tắc làm hiệu ứng cho skill

Ngày: 2026-12-04. Áp dụng cho mọi skill mới, của mọi champion. Hiệu ứng trong thư viện pixelfx chỉ là điểm xuất phát; skill nào không có hiệu ứng khớp thì tự làm hiệu ứng mới theo mục 4.

## 1. Hiệu ứng được vẽ thế nào trong game

- Thư viện: [pixelfx](https://github.com/patch-gg/pixelfx) (MIT). Bản copy dùng trong game nằm ở `packages/client/src/vendor/pixelfx/` (`core/` + các hiệu ứng đã chọn trong `fx/`). Commit gốc ghi trong file `VERSION`.
- `packages/client/src/render/pixelFx.ts` (`PixelFxLayer`): mỗi lần vẽ, mọi hiệu ứng ghi vào 2 frame có cùng kích thước vùng camera, 1 pixel hiệu ứng = 1 pixel thế giới (cùng lưới với sprite), rồi upload thành 3 texture:
  - `back`: màu và ánh sáng gộp chung, nằm dưới sprite (`drawBack` của hiệu ứng, ví dụ nửa xa của vòng tròn).
  - `front color`: blend thường, nằm trên sprite.
  - `front light`: blend ADD. Ánh sáng cộng thẳng lên cảnh, và bloom bắt được phần này.
- Lớp này mô phỏng và vẽ 30 lần/giây, đúng tốc độ khung hình mà pixelfx thiết kế; mô phỏng hạt bên trong vẫn chia bước 120 Hz. Khi không có hiệu ứng nào đang chạy thì không upload.
- `packages/client/src/render/fx.ts` (`FxRenderer`): nhận `FxEvent` từ sim, chọn hiệu ứng, đặt vị trí, màu, thời điểm. Chỉ đọc sự kiện, không đổi trạng thái trận.
- Giới hạn: tối đa 40 hiệu ứng cùng lúc. Hiệu ứng có cờ `minor` (trúng đòn, quái chết) tối đa 18; khi vượt giới hạn, hiệu ứng `minor` mới bị bỏ.

## 2. Quy tắc bắt buộc

| Mục | Quy tắc | Lý do |
|---|---|---|
| Độ phân giải | Hiệu ứng skill vẽ bằng pixelfx ở pixel gốc. Không dùng sprite glow mượt hoặc `Graphics` vẽ vòng tròn ở độ phân giải màn hình. Ngoại lệ: chữ số sát thương, nguồn sáng Phaser (`flash`) | Trộn 2 kiểu làm hiệu ứng lệch lưới pixel với sprite |
| Tỉ lệ | 1 m = 16 px. Nhân vật mẫu của pixelfx 24×38 px, Tiêu Viêm 22×34 px, nên vẽ ở đúng cỡ thư viện. Bán kính hình ≥ bán kính vùng sát thương × 16, và ≤ 1,4 lần số đó | Người chơi đọc vùng trúng đòn từ hình |
| Thời điểm | Server gây sát thương ngay khi skill phát (sau `castTime`) hoặc sau `delay` của skill. Khung va chạm của hiệu ứng phải trùng thời điểm đó: dùng `skip` để bỏ phần lấy đà, `delay` để chờ. Thời điểm va chạm đọc từ hằng số trong file hiệu ứng, khai báo trong `fx.ts` với tên `<TÊN>_HIT` | Hình nổ trước hoặc sau lúc quái mất máu làm đòn đánh trông trượt |
| Hướng | Hiệu ứng có hướng vẽ quay sang phải. Bay theo hướng ngắm: `angle = atan2`. Chém trái/phải: `flip` | Quy ước của pixelfx |
| Màu | Dải màu từ tối đến sáng, 7–9 bước, dùng `PAL.*` hoặc `rampFrom(màu)`. Chỉ lõi nóng nhất dùng màu trắng. Mảnh đá/bụi dùng `STONE = '#3c4f52'` | Đá màu tím mặc định của thư viện lệch tông với nền xanh ngọc |
| Ánh sáng | `light` 0,35–0,6 cho hiệu ứng lớn. `flash` của Phaser: intensity ≤ 1,5, bán kính ≤ 2,5 lần vùng sát thương | Đã gặp: Bát Cực Băng `light` 0,8 và Phật Nộ Hỏa Liên `flash` 4 cộng với bloom làm cả màn hình trắng |
| Hiệu năng | Mỗi hiệu ứng ≤ 1,5 ms mỗi lần vẽ (trung bình, đo ở mục 4). Hiệu ứng có thể xuất hiện hàng chục lần mỗi giây phải gắn `minor` và ≤ 0,1 ms | Mục tiêu 60 FPS khi có 4 người và 150 quái |
| Thân hình | Không dùng hiệu ứng vẽ lên thân nhân vật mẫu (`meta.actor` + dùng `o.actor` khi vẽ, ví dụ `status/*`, `holy/heal`, `arcane/blink-*`) | Hiệu ứng sẽ vẽ hình nhân xám của thư viện đè lên champion |
| Bản quyền | Được dùng motif chung (hoa sen, ấn, chưởng, sét). Không chép hình, nhân vật, logo của game khác | Quy tắc của dự án và của pixelfx |

Màu theo nguyên tố:

| Nguyên tố | Dải màu |
|---|---|
| Hỏa | `PAL.fire`, `PAL.ember` |
| Lôi | `PAL.arcane` (tím Tử Vân) |
| Thể | `THE_PAL` trong `fx.ts` |
| Kim | `PAL.metal` |
| Thủy | `PAL.water` |
| Thổ | `PAL.earth` |
| Mộc | `PAL.leaf` |
| Ám | `PAL.shadow` |
| Hỗn hợp (`none`) | `PAL.holy` |
| Dị hỏa | `rampFrom(màu dị hỏa)` |

## 3. Bắt đầu một skill mới

1. Viết một dòng mô tả hình: skill là gì, chuyển động ra sao, bảng màu, thời lượng, điểm va chạm. Ví dụ: "Phật Nộ Hỏa Liên: đóa sen lửa nhiều lớp cánh (mỗi dị hỏa một lớp màu) xoay và bay vòng cung tới điểm ngắm; chạm đất thì cánh bung ra thành vòng lửa theo từng lớp màu, lõi trắng, khói tan sau 1,5 giây; va chạm ở khung đầu tiên lúc chạm đất."
2. Tìm trong thư viện (`vendor/pixelfx`, chạy `nvm use 24` trước):

   ```bash
   node tools/list.mjs <từ khóa tiếng Anh>
   ```

   Render các ứng viên rồi mở `records/<id>/contact.png` để xem:

   ```bash
   node tools/render.mjs <loại>/<tên>
   ```

3. Nếu một hiệu ứng có sẵn, sau khi đổi `palette` và option, khớp với mô tả thì làm theo mục 5a. Nếu không, làm theo mục 4.

## 4. Tự làm hiệu ứng mới

Thư mục riêng của dự án: `packages/client/src/vendor/pixelfx/fx/tutien/`. Đây là bản duy nhất, được commit vào repo. `vendor/pixelfx/src/fx/tutien` là symlink trỏ tới thư mục này, nên tool của pixelfx đọc và ghi đúng file đó. `vendor/` nằm trong `.gitignore`; máy mới phải clone lại pixelfx rồi tạo lại symlink:

```bash
git clone --depth 1 https://github.com/patch-gg/pixelfx.git vendor/pixelfx
```

```bash
ln -sfn ../../../../packages/client/src/vendor/pixelfx/fx/tutien vendor/pixelfx/src/fx/tutien
```

Quy ước file: tên không dấu, kebab-case theo tên skill (`phat-no-hoa-lien.js`), import từ `../../core/index.js`, có `meta.options.palette` và `seed`, và không dùng `Math.random`.

Các bước làm (theo quy trình của skill `pixelfx`, đọc `vendor/pixelfx/docs/AUTHORING.md` trước):

1. Tạo file mẫu:

   ```bash
   node tools/new.mjs tutien/<tên>
   ```

2. Nếu hướng hình chưa rõ, làm 3–5 bản nháp khác nhau (`<tên>-a.js` … `-e.js`), render hết và chọn 1–2 bản để hỏi bạn.
3. Lặp tối thiểu 3 vòng: render, xem `contact.png`, sửa lỗi nặng nhất trước. Dùng `--gif` hoặc `--mp4` để xem chuyển động.
4. Kiểm tra cho đến khi sạch lỗi (vẽ tràn khung, không kết thúc rỗng, lặp có vết nối, khung chậm):

   ```bash
   node tools/check.mjs tutien/<tên>
   ```

5. Xóa các bản nháp không dùng.
6. Ghi hằng số thời điểm va chạm ở đầu file, ví dụ `export const HIT = 0.42`, để `fx.ts` canh `skip`/`delay` mà không phải đoán.

## 5. Nối vào game

**a. Hiệu ứng có sẵn trong thư viện:** copy file hiệu ứng, và `_lib.js` của cùng loại nếu file import nó, từ `vendor/pixelfx/src/fx/<loại>/` sang `packages/client/src/vendor/pixelfx/fx/<loại>/`.

**b. Logic skill (`packages/shared`):** thêm skill vào data champion (combo, nguyên tố, cooldown, `castTime`, `minRealm`, `effect`). Skill cần cơ chế chưa có trong 9 khối (`nova`, `wave`, `dash`, `lotus`, `seal`, `pull`, `sweep`, `push`, `buff`) thì thêm kiểu vào `SkillEffect` (`types.ts`) và xử lý logic trong `World.fire()`.

**c. Hình (`packages/client/src/render/fx.ts`):** import module, rồi gọi `this.px.spawn(module, { x, y, palette, ... })` trong `skill()`. Các option của `spawn`:

| Option | Tác dụng |
|---|---|
| `x`, `y` | Gốc hiệu ứng, tính bằng pixel thế giới (chân nhân vật hoặc điểm va chạm) |
| `angle`, `flip` | Xoay hoặc lật |
| `palette`, `light`, `seed` + option riêng của hiệu ứng | Truyền thẳng cho pixelfx |
| `skip` | Bỏ qua phần đầu hiệu ứng (giây) |
| `delay` | Chờ trước khi chạy (giây) |
| `life` | Tự dừng và mờ dần sau ngần ấy giây (cho hiệu ứng lặp) |
| `move(t)` | Trả về vị trí mới mỗi lần vẽ (đạn bay, bám theo nhân vật) |
| `minor` | Hiệu ứng xuất hiện nhiều, bị bỏ khi vượt giới hạn |

Hiện `fx.ts` chọn hình theo `effect.kind`. Khi có champion thứ hai dùng chung kiểu khối mà cần hình khác, chuyển sang bảng tra theo `<champion>/<combo>` và dùng `kind` làm hình mặc định.

## 6. Kiểm tra trong game

- Chạy `npm run dev`. Bản dev có `window.__game`: gửi input bằng `scene.session.send(...)` và chụp canvas giữa hiệu ứng ở zoom 3. Khi khung trình duyệt đang ẩn, phải tự chạy vòng lặp bằng `__game.step()`.
- Xem 3 điều: hình có che mất champion không, có cháy trắng không, vùng hình có khớp vùng sát thương không.
- Đo bằng overlay FPS (Cài đặt → hiện FPS). Dòng "Hiệu ứng pixel" ghi số hiệu ứng, ms vẽ và ms upload.
- Ghi kết quả vào PROGRESS.md.

## 7. Bảng hiệu ứng đang dùng (Tiêu Viêm)

| Skill / sự kiện | Hiệu ứng pixelfx | Ghi chú |
|---|---|---|
| EEE Bát Cực Băng | `impacts/ground-slam` | `light` 0,35, `reach` theo bán kính × 3 nhịp |
| QQE Diễm Phân Phệ Lãng Xích | `fire/fireball` | bay theo `move`, `angle` theo hướng ngắm |
| WWW Tam Thiên Lôi Động | `lightning/zap-hit` × 2 | điểm đi và điểm đến |
| WEE Hấp Chưởng | `explosions/implosion` | |
| QEE Huyền Trọng Xích | `melee/heavy-cleave` | `skip` = `CLEAVE_HIT` − 0,04, `flip` theo hướng |
| QQQ Phật Nộ Hỏa Liên | `fire/fireball` + `explosions/plasma-explosion` (mỗi màu một lần) + `impacts/ground-slam` | tạm dùng; nên làm hiệu ứng riêng `tutien/phat-no-hoa-lien` |
| QQW Thiên Hỏa Tam Huyền Biến | `fire/fire-tornado` | `life` 0,9 giây, bám theo nhân vật |
| QWW Tử Vân Dực | `holy/feather-burst` | palette tím |
| QWE Đế Ấn Quyết | `holy/smite` | canh `SMITE_HIT` với `delay` của skill |
| WWE Đại Thiên Tạo Hóa Chưởng | `projectiles/plasma-shot` | tạm dùng; nên làm hình bàn tay chưởng riêng |
| Trúng đòn | `impacts/hit-spark` | `minor`, màu theo nguyên tố |
| Quái chết, Khí loạn | `spawn/poof` | `minor` |
| Lên cấp | `holy/feather-burst` | palette xanh |
| Tấn thăng | `holy/holy-pillar` + `impacts/ground-slam` | |
| Lôi kiếp | `lightning/lightning-strike` | canh `STRIKE_HIT` với thời gian báo trước |
