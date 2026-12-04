# Tu Tiên Thủ Thành — Research & câu hỏi cần chốt

Ngày: 2026-12-04 · Trạng thái: **chờ bạn trả lời các câu hỏi ở mục 8**, chưa code gì.

---

## 1. Tóm tắt ý tưởng (theo những gì bạn mô tả)

- Game co-op online trên web, nhiều người cùng thủ thành. Không có trụ: chính các champion là lực lượng phòng thủ.
- Champion lấy từ truyện tu tiên (Đấu Phá Thương Khung, Vũ Động Càn Khôn, Đại Chúa Tể...). Làm Tiêu Viêm trước.
- Skill kiểu Invoker: 3 nút Q/W/E là 3 "nguyên tố" (mỗi nút 1 màu, 1 chỉ số), nhấn tổ hợp rồi R để ra skill.
- Level trong trận → 1 điểm skill tree mỗi level. Level map sang cảnh giới (Đấu Giả → Đấu Đế). Tới mốc thì phải tấn thăng (ngồi thiền / lôi kiếp), sau tấn thăng ngoại hình và màu skill đổi.
- Cơ chế riêng từng champion. Tiêu Viêm: dị hỏa spawn ngẫu nhiên, nhặt về rồi luyện hóa 5–10s, skill (vd Phật Nộ Hỏa Liên) đổi theo các màu lửa đã nuốt.
- Fog of war 3 trạng thái, sau này có cắm mắt.
- Đồ họa pixel art có ánh sáng động, sương, bloom (tham chiếu Sea of Stars và 2 ảnh demo bạn gửi).
- Hosting free: Supabase + Cloudflare Durable Objects.

---

## 2. Engine: so sánh và đề xuất

| Tiêu chí | Godot 4.x (export web) | Phaser 4 (TypeScript) | PixiJS v8 + tự viết |
|---|---|---|---|
| Renderer trên web | Chỉ Compatibility (WebGL 2). Bản Forward+/Mobile không chạy được trên web | WebGL, hệ Filter mới thay preFX/postFX | WebGL/WebGPU |
| Ánh sáng 2D + normal map | Có sẵn, editor hỗ trợ tốt nhất | Có từ v4: bật light bằng 1 method, normal map, cone light (v4.2) | Phải tự viết shader |
| Particle trên web | GPUParticles2D có báo cáo giật lần đầu bắn (compile shader, cache không hoạt động trên web), có bản bị mất particle; nhiều người chuyển sang CPUParticles | ParticleEmitter (CPU, batch vẽ) | Thư viện ngoài hoặc tự viết |
| Dung lượng tải | Bản engine wasm khoảng 8–10 MB sau nén (cần đo lại) | Khoảng 1–1.5 MB min, ~400 KB gzip (cần đo lại) | Nhỏ hơn Phaser |
| Server multiplayer trên Durable Objects | DO chỉ chạy JS/TS/Wasm của Worker, không chạy Godot headless. Logic trận đấu phải viết **2 lần** (GDScript ở client + TS ở server) | Logic trận viết 1 lần bằng TS, client và DO import chung | Như Phaser |
| Đa luồng trên web | Cần header COOP/COEP cho SharedArrayBuffer; mặc định export single-thread | Single-thread, JS bình thường | Như Phaser |

**Đề xuất: Phaser 4 + TypeScript + Vite, repo dạng monorepo:**

```
packages/
  shared/   # logic mô phỏng trận: champion, skill, quái, va chạm, fog — không phụ thuộc Phaser
  client/   # Phaser: render, input, particle, âm thanh, UI
  server/   # Cloudflare Worker + Durable Object: import shared/, chạy tick authoritative
```

Lý do chính: với Durable Objects, nếu logic trận nằm trong `shared/` thì client dùng nó để dự đoán chuyển động (client prediction) và server dùng nó để tính kết quả thật. Với Godot thì mỗi skill phải viết và giữ đồng bộ ở 2 ngôn ngữ, mỗi champion mới nhân đôi công sức.

Cái mất khi bỏ Godot: không có editor scene/tilemap/particle trực quan. Bù lại bằng: Tiled (editor map miễn phí, Phaser đọc được file .tmj), và 1 trang debug tự viết để chỉnh particle bằng slider.

---

## 3. Kiến trúc online (free tier)

### 3.1 Phân vai

| Thành phần | Dùng cho |
|---|---|
| Cloudflare Pages | Host file tĩnh của client |
| Cloudflare Worker | Matchmaking đơn giản, tạo phòng, kiểm tra JWT của Supabase |
| Durable Object (1 object = 1 phòng) | Chạy vòng lặp trận đấu authoritative, nhận input qua WebSocket, gửi snapshot |
| Supabase | Đăng nhập, hồ sơ người chơi, champion đã mở, lịch sử trận, bảng xếp hạng |

Supabase Realtime không dùng cho gameplay: nó chỉ chuyển tiếp tin nhắn, không chạy được logic server, nên không chống được client gửi số liệu giả và không giải quyết được xung đột (2 người cùng nhặt 1 dị hỏa).

### 3.2 Giới hạn free của Durable Objects (đã kiểm tra docs, 2026-12)

- DO có trên gói Workers Free từ 2025-04-07, chỉ loại SQLite-backed.
- 100.000 request/ngày, 13.000 GB-s duration/ngày, reset 00:00 UTC. Vượt giới hạn thì thao tác tiếp theo **báo lỗi**, không tính tiền.
- Tin WebSocket **gửi ra** từ DO: miễn phí. Tin **gửi vào**: tính 20 tin = 1 request.
- Phòng đang chạy vòng lặp tick thì không hibernate được, nên bị tính duration suốt trận.

Ước tính (128 MB/DO):
- Duration: 13.000 / 0,128 ≈ 101.000 giây ≈ **28 giờ phòng chạy/ngày** cho tất cả phòng cộng lại (vd 56 trận × 30 phút).
- Request: client gửi input liên tục 20 lần/s × 4 người = 80 tin/s → ~6,9 giờ/ngày là hết. Nếu chỉ gửi **khi có sự kiện** (click phải, bấm phím, ~5 tin/s/người) → ~28 giờ/ngày. → **Thiết kế input dạng sự kiện, không stream liên tục.** Điều khiển click chuột phải hợp với cách này.

Supabase free: 500 MB DB, project bị tạm dừng nếu không có hoạt động 1 tuần (cần ping định kỳ hoặc chấp nhận).

### 3.3 Netcode

- Server tick 20 Hz, snapshot gửi 10–20 Hz, mã hóa nhị phân (không JSON) để giảm băng thông.
- Client: dự đoán chuyển động của chính mình, nội suy vị trí người chơi khác và quái trễ ~100 ms.
- Số lượng quái quyết định băng thông: 300 quái × 8 byte × 15 Hz ≈ 36 KB/s mỗi client. Nếu muốn kiểu Vampire Survivors (hàng trăm quái), cần gửi theo vùng nhìn thấy (fog giúp ở đây: quái trong vùng tối không cần gửi) hoặc gửi seed sinh quái để client tự tính. → xem câu hỏi G4.
- Server làm chủ fog: quái nằm ngoài tầm nhìn của đội không được gửi xuống client → không hack map được.

---

## 4. Ngân sách hiệu năng (browser)

Mục tiêu: 60 FPS trên laptop tích hợp GPU (Intel Iris / Apple M1), RAM tab < 400 MB, tải lần đầu < 15 MB.

| Hạng mục | Cách làm |
|---|---|
| Độ phân giải render | Vẽ ở 640×360 (pixel art), scale nguyên lần lên màn hình. Shader ánh sáng/bloom chạy trên 640×360 thay vì 1920×1080 → ít hơn 9 lần pixel |
| Fog of war | 1 texture nhỏ (mỗi tile 1 pixel), cập nhật vài lần/giây, làm mờ bằng shader. Không vẽ từng ô đen |
| Particle | Giới hạn tổng số hạt toàn màn hình (vd 2.000), pool hạt dùng lại, giảm số hạt khi FPS tụt |
| Quái | Object pool, spatial hash cho va chạm (không so từng cặp) |
| Ánh sáng động | Giới hạn số light cùng lúc (vd 16); skill nhỏ dùng sprite phát sáng thay vì light thật |
| Texture | Gộp vào atlas; mỗi cảnh giới ngoại hình = 1 atlas tải khi cần |
| Đo | Overlay FPS, frame time, số draw call, số hạt, heap JS — có ngay từ demo đầu tiên |

---

## 5. Đề xuất hệ thống skill (để bạn sửa)

### 5.1 Ba nguyên tố Q/W/E

Bạn liệt kê 4 chỉ số (sức mạnh, mana, agi, thể lực) nhưng có 3 nút. Đề xuất gộp:

| Nút | Tên đề xuất | Chỉ số gắn kèm | Màu gợi ý | Skill nhiều nút này thì |
|---|---|---|---|---|
| Q | Lực (thể + lực) | Sát thương, máu, giáp | Đỏ cam | Đánh gần, đỡ đòn, knockback |
| W | Khí (đấu khí / linh lực / mana) | Sát thương nguyên tố, phạm vi, hồi khí | Xanh lam | AoE, đánh xa, khống chế |
| E | Tốc (thân pháp) | Tốc chạy, tốc đánh, hồi chiêu | Xanh lục / tím | Lướt, dịch chuyển, đánh liên hoàn |

Mỗi tổ hợp 3 viên → 1 skill. Sát thương skill = base + Σ (số viên × chỉ số tương ứng × hệ số).

### 5.2 Có thứ tự hay không

| Cách | Số tổ hợp | Hệ quả |
|---|---|---|
| Không thứ tự (giống Invoker) | 10 | QQW = QWQ = WQQ. Dễ nhớ; 10 skill/champion là đủ dùng |
| Có thứ tự | 27 | Phải thiết kế 27 skill, hoặc phần lớn tổ hợp không ra gì. Bấm sai thứ tự là hỏng → khó trong lúc đông quái và có độ trễ mạng |

Đề xuất: **không thứ tự**, 10 tổ hợp; champion mở dần skill theo cảnh giới (đầu trận chỉ có 2–3 tổ hợp dùng được).

### 5.3 Skill tree + level

Gợi ý:

- **Level trong trận, reset mỗi trận** (giống Dota). Cap 30. Mỗi level 1 điểm.
- 10 cảnh giới × 3 level = 30. Ở level 3, 6, 9... XP vẫn tích nhưng không lên level tiếp được (bình cảnh) cho tới khi tấn thăng.
- Điểm dùng cho: (a) nâng cấp từng nguyên tố Q/W/E (tăng chỉ số → mọi skill dùng nguyên tố đó mạnh lên), (b) node của từng skill (thêm hiệu ứng, chọn nhánh tiến hóa).
- Sau level 30: "đỉnh phong" vô hạn, mỗi level chỉ +% chỉ số nhỏ, không có điểm → có chỗ cho trận dài mà không phá cân bằng.
- Tiến trình lâu dài (lưu Supabase): mở champion, skin, không ảnh hưởng chỉ số → giữ co-op công bằng.

Các lựa chọn khác: cap 60 với level lên nhanh kiểu Vampire Survivors (mỗi 20–40 s lên 1 cấp); hoặc level vĩnh viễn ngoài trận kiểu RPG. Xem câu hỏi S5.

### 5.4 Mapping cảnh giới Đấu Phá (bản nháp)

| Level | Cảnh giới | Kiểu tấn thăng |
|---|---|---|
| 1–3 | Đấu Giả | — |
| 4–6 | Đấu Sư | Ngồi thiền |
| 7–9 | Đại Đấu Sư | Ngồi thiền |
| 10–12 | Đấu Linh | Ngồi thiền |
| 13–15 | Đấu Vương | Ngồi thiền (mọc cánh đấu khí) |
| 16–18 | Đấu Hoàng | Ngồi thiền |
| 19–21 | Đấu Tông | Lôi kiếp nhỏ |
| 22–24 | Đấu Tôn | Lôi kiếp |
| 25–27 | Đấu Thánh | Lôi kiếp lớn |
| 28–30 | Đấu Đế | Lôi kiếp lớn |

Ví dụ của bạn (1–3 Đấu Giả, 12–13 Đấu Tông) không khớp với bảng này — cần bạn chốt (câu S6).

### 5.5 Dị hỏa của Tiêu Viêm (bản nháp, cần bạn kiểm tra theo truyện)

| Dị hỏa | Màu đề xuất | Hiệu ứng khi đã nuốt |
|---|---|---|
| Thanh Liên Địa Tâm Hỏa | Xanh lục | Đốt lan theo thời gian |
| Vẫn Lạc Tâm Viêm | Tím nhạt / vô sắc | Đốt xuyên giáp |
| Cốt Linh Lãnh Hỏa | Trắng lạnh | Làm chậm |
| Tam Thiên Diễm Viêm Hỏa | Đỏ tím | Hồi máu khi gây sát thương |
| Hư Vô Thôn Viêm | Đen | Hút máu / xóa buff quái |

Phật Nộ Hỏa Liên: số màu lửa đã nuốt = số lớp cánh sen, mỗi lớp mang hiệu ứng của dị hỏa tương ứng.

### 5.6 Kiến trúc champion tổng quát (để thêm nhân vật chỉ cần data + art)

```ts
// Champion = data, không phải class riêng
ChampionDef {
  id, name, novel,
  realms: RealmDef[]          // tên cảnh giới, level range, kiểu tấn thăng, sprite set
  orbs: { Q, W, E }           // tên, màu, chỉ số gắn kèm (có thể đổi tên theo truyện)
  skills: SkillDef[]          // combo, mở ở cảnh giới nào, các tier tiến hóa, VFX theo tier
  skillTree: NodeDef[]
  mechanics: MechanicId[]     // vd "di_hoa" — module dùng chung, gắn vào bằng id
}

SkillDef {
  combo: "QQW",               // không thứ tự → sắp xếp lại trước khi tra
  effects: EffectDef[]        // ghép từ các khối chung: projectile, aoe, dash, dot, slow, summon...
  tiers: [{ minRealm, scale, vfx }]
}
```

Cơ chế đặc biệt (dị hỏa, ngồi thiền...) là module có hook: `onLevelUp`, `onPickup`, `onCastSkill(modify)`, `onTick`. Champion mới khai báo dùng module nào; module mới không phải sửa code cũ.

---

## 6. Đồ họa

Đặc điểm cần lấy từ Sea of Stars / 2 ảnh demo của bạn:
- Pixel art góc nhìn 3/4 top-down, nhân vật khoảng 24–32 px chiều cao ở độ phân giải 640×360.
- Ánh sáng động (đèn lồng, skill lửa chiếu sáng xung quanh), bóng đổ, bloom nhẹ, sương mù trôi, hạt bay (hoa, đom đóm).
- Skill là hiệu ứng mượt (không pixel) chồng lên nền pixel — ảnh 2 của bạn làm vậy.

Rủi ro lớn nhất của dự án là **art**, không phải code: mỗi champion × 10 cảnh giới × (đi, đánh, cast, ngồi thiền) × 4–8 hướng. Ví dụ 4 hướng × 4 animation × 6 frame × 10 cảnh giới = 960 frame/champion. Xem câu hỏi A1–A3.

Demo HTML sẽ dùng hình khối + particle + ánh sáng thật để thử cảm giác, chưa có sprite.

---

## 7. Lưu ý bản quyền

Tiêu Viêm, Lâm Động, Mục Trần... là nhân vật của Thiên Tằm Thổ Đậu, phim hoạt hình do Tencent/Yuewen giữ quyền. Làm game fan phi thương mại thì rủi ro thấp; nếu có kiếm tiền (quảng cáo, bán skin) thì có thể bị gỡ. Thiết kế dạng data như mục 5.6 cho phép đổi tên/ngoại hình nhân vật sau này mà không sửa code. Câu L1.

---

## 8. Câu hỏi cần bạn quyết định

Trả lời theo mã (vd "G1: b"). Dòng **[Đề xuất]** là lựa chọn mình nghiêng về, không phải đã chốt.

### Gameplay chung
- **G1. Thủ cái gì?** (a) 1 trận nhãn / linh mạch ở giữa map, quái đi từ nhiều hướng; (b) quái đi theo đường (lane) cố định tới căn cứ; (c) nhiều điểm cần giữ, mất hết thì thua. [Đề xuất: a]
- **G2. Số người 1 phòng?** 1–4? 1–6? Chơi solo được không? [Đề xuất: 1–4, solo được]
- **G3. Độ dài 1 trận và điều kiện thắng?** Sống qua N wave / đánh boss cuối / vô hạn tính điểm. [Đề xuất: 20 wave + boss, ~25 phút]
- **G4. Mật độ quái?** (a) hàng trăm quái yếu cùng lúc như Vampire Survivors; (b) vài chục quái mạnh hơn như TD/MOBA. Ảnh hưởng FPS và băng thông (mục 3.3). [Đề xuất: b, có wave đặc biệt đông quái]
- **G5. Đánh thường:** tự động đánh mục tiêu gần nhất (như VS) hay click phải vào quái mới đánh (như MOBA)?
- **G6. Di chuyển:** chỉ click chuột phải? Lưu ý WASD trùng nút W của Q/W/E. [Đề xuất: click phải để đi, giữ chuột phải để đi liên tục]
- **G7. Camera** khóa vào nhân vật luôn, hay có phím mở khóa để nhìn chỗ khác?
- **G8. Chết thì sao?** Hồi sinh sau X giây / đồng đội cứu / mất bớt XP?
- **G9. Quái:** chủ đề gì (ma thú, Hồn Điện, quái chung không theo truyện)? Có boss là nhân vật phản diện trong truyện không?
- **G10. Có nhặt đồ / tiền / đan dược trong trận không?** (vd đan dược hồi máu, luyện đan dùng nguyên liệu rơi từ quái)

### Skill
- **S1. Có thứ tự hay không thứ tự** (mục 5.2)? [Đề xuất: không thứ tự]
- **S2. 3 nguyên tố là gì?** Đồng ý bảng 5.1 (Lực / Khí / Tốc) hay đổi? Tên nguyên tố có đổi theo từng truyện không?
- **S3. Sau khi nhấn R:** skill bắn ngay, hay lưu vào ô (như Invoker có 2 ô D/F) để bấm sau?
- **S4. Tài nguyên:** (a) 1 thanh đấu khí chung + cooldown từng skill; (b) 3 thanh riêng Lực/Khí/Tốc, skill tiêu viên nào thì trừ thanh đó; (c) chỉ cooldown. [Đề xuất: a]
- **S5. Level:** cap 30 + đỉnh phong vô hạn, reset mỗi trận (mục 5.3)? Hay level vĩnh viễn? Hay nhanh kiểu VS cap 60?
- **S6. Bảng cảnh giới 5.4** — chốt số level mỗi cảnh giới, và cảnh giới nào thiền / cảnh giới nào lôi kiếp.
- **S7. Tấn thăng:** trong lúc thiền bị đánh thì sao — gián đoạn và làm lại / vẫn xong nhưng mất máu / tẩu hỏa nhập ma (debuff)? Lôi kiếp là các tia sét rơi vào vùng quanh mình cần né (cả đồng đội và quái bị trúng)?
- **S8. Danh sách skill Tiêu Viêm theo thứ tự trong truyện:** mình có nháp (Bát Cực Băng, Diễm Phân Phệ Lãng Xích, Tam Thiên Lôi Động, Phật Nộ Hỏa Liên, Đế Ấn Quyết, Thiên Hỏa Tam Huyền Biến, Đại Thiên Tạo Hóa Chưởng...) nhưng thứ tự và combo cần bạn chốt vì bạn nắm truyện. Mình sẽ gửi bảng gán combo cho bạn sửa sau khi chốt S1–S4.

### Cơ chế riêng (Tiêu Viêm)
- **D1. Dị hỏa:** spawn bao lâu 1 lần, ở đâu (vùng nguy hiểm có quái canh)? Có canh tranh giữa người chơi không (chỉ Tiêu Viêm nhặt được, hay ai nhặt cũng có buff khác)?
- **D2. Luyện hóa 5–10s:** đứng yên, bị đánh thì gián đoạn? Thất bại có hậu quả?
- **D3.** Bảng dị hỏa 5.5: chốt danh sách, màu, hiệu ứng.

### Fog of war
- **F1.** Vùng đã khám phá: chung cho cả đội hay riêng từng người? [Đề xuất: chung cả đội]
- **F2.** Bán kính nhìn có tăng theo cảnh giới không?
- **F3.** Cắm mắt: làm ở bản đầu hay để sau? Mắt lấy ở đâu (mua, nhặt, cooldown)?

### Đồ họa / art
- **A1. Ai làm art?** Bạn tự vẽ / thuê / dùng asset pack (itch.io) / AI sinh? Có ngân sách không?
- **A2. Số hướng nhìn của nhân vật:** 4 hướng (ít art) hay 8 hướng?
- **A3. Ngoại hình theo cảnh giới:** đổi toàn bộ sprite mỗi cảnh giới (10 bộ), hay 1 bộ thân + thay áo/tóc/hào quang theo lớp (ít art hơn, đổi được nhiều)? [Đề xuất: lớp]
- **A4. Map:** 1 map cố định thiết kế tay, hay sinh ngẫu nhiên mỗi trận?

### Kỹ thuật
- **T1. Engine:** đồng ý Phaser 4 + TypeScript (mục 2)? Hay vẫn muốn Godot?
- **T2. Demo HTML:** phạm vi đề xuất ở mục 9 có đủ không?
- **T3.** Có cần chạy trên điện thoại không? (Q/W/E/R + click phải gần như không dùng được trên cảm ứng)

### Khác
- **L1.** Dự định phi thương mại hay có kiếm tiền (mục 7)?
- **L2.** Ngôn ngữ trong game: tiếng Việt / tiếng Anh / cả hai?

---

## 9. Demo HTML đề xuất (làm sau khi bạn chốt)

Mục tiêu: kiểm tra cảm giác điều khiển + skill + hiệu năng, chưa có online, chưa có art.

1. 1 file `demo/index.html` chạy Phaser 4 từ CDN, mở thẳng bằng trình duyệt.
2. Tiêu Viêm (hình tròn + ánh sáng), click phải để đi, đánh thường.
3. Q/W/E + R với 4–5 skill, viên nguyên tố hiển thị quanh nhân vật đúng màu.
4. Fog of war 3 trạng thái trên map tile đơn giản.
5. Quái đi tới trận nhãn theo wave; XP, level, bình cảnh, ngồi thiền tấn thăng → màu hào quang + màu skill đổi.
6. 2 dị hỏa spawn ngẫu nhiên, nhặt + luyện hóa → Phật Nộ Hỏa Liên đổi màu/kích thước.
7. Overlay đo: FPS, frame time, số quái, số hạt, heap JS. Nút tăng số quái để tìm ngưỡng tụt FPS.

---

## Nguồn

- [Durable Objects pricing](https://developers.cloudflare.com/durable-objects/platform/pricing)
- [Durable Objects free tier changelog 2025-04-07](https://developers.cloudflare.com/changelog/2025-04-07-durable-objects-free-tier)
- [Durable Objects limits](https://developers.cloudflare.com/durable-objects/platform/limits)
- [Godot 4.5 — Exporting for the Web](https://docs.godotengine.org/fr/4.5/_sources/tutorials/export/exporting_for_web.rst.txt)
- [Godot forum — particle shader compilation lag on web](https://forum.godotengine.org/t/handling-particle-shader-compilation-lag-in-godot-4-web-compatibility-renderer/36170)
- [Godot forum — particles not working in web export](https://forum.godotengine.org/t/cpu-gpu-particles2d-not-working-in-web-export/92342)
- [Phaser 4 dynamic lighting](https://phaser.io/news/2026/05/phaser-4-dynamic-lighting)
- [Phaser 4 filter system](https://phaser.io/news/2026/05/phaser-4-filter-system)
- [Phaser v4.2.0 released](https://phaser.io/news/2026/06/phaser-v4-2-0-released)
