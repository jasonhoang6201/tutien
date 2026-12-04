# Thiết kế v1 (sau vòng trả lời đầu tiên)

Ngày: 2026-12-04. File này gom câu trả lời của bạn và các đề xuất mới. Dòng có **[CHỜ DUYỆT]** là phần mình tự đề xuất, bạn chưa chốt.

---

## 1. Trả lời các câu bạn hỏi lại

### 1.1 Có hosting free nào khác ngoài Cloudflare không, có ảnh hưởng tới Phaser/Godot không

| Lựa chọn | Free thật? | Server chạy logic trận? | Ghi chú |
|---|---|---|---|
| **Cloudflare Durable Objects** | Có, không cần thẻ | Có (JS/TS) | Không ngủ, không cold start dài. Giới hạn ở tài liệu 01 mục 3.2 |
| Oracle Cloud Always Free (VM ARM) | Có, nhưng đăng ký cần thẻ, hay hết slot | Có, chạy gì cũng được (kể cả Godot headless) | Phải tự quản lý server, tự cài SSL |
| Render.com free | Có | Có | Ngủ sau 15 phút không có request, đánh thức mất ~1 phút |
| Fly.io / Railway | Không còn gói free lâu dài | | |
| P2P WebRTC (máy 1 người chơi làm host) | Có | Máy host chạy logic | Host thoát là trận dừng; người ở mạng chặn NAT cần TURN server (thường tốn phí) |

Kết luận: **giữ Cloudflare Durable Objects**. Đây là lựa chọn free duy nhất trong bảng vừa không cần thẻ, vừa không ngủ, vừa chạy được logic server. Vì DO chạy JS/TS nên lựa chọn hosting này kéo theo việc chọn Phaser + TypeScript (logic trận viết một lần, client và server dùng chung). Nếu đổi sang Oracle VM thì Godot dùng được, nhưng bạn phải tự quản lý một server Linux.

### 1.2 "Gửi input" và "gửi event" khác gì nhau

Cả hai đều gửi thao tác của người chơi lên server, khác nhau ở **khi nào** gửi:

- **Stream input:** mỗi tick (20 lần/giây) client gửi trạng thái phím/chuột hiện tại, kể cả khi không có gì thay đổi.
- **Event:** chỉ gửi khi có thay đổi: nhấn phím, nhả phím, click chuột phải, nhấn R. Đứng yên thì không gửi gì.

WebSocket chạy trên TCP nên tin không bị mất. Vì vậy gửi theo event không làm phản hồi chậm hơn, còn số tin gửi lên giảm 5 đến 20 lần. **Chọn event.** Thêm cách sau để chống lag: client tự di chuyển nhân vật của mình ngay khi nhấn (client prediction), server gửi vị trí chuẩn về, nếu lệch thì client chỉnh dần trong ~100 ms thay vì giật về.

### 1.3 Render độ phân giải thấp rồi phóng to: trông thế nào

Xem demo `demo/index.html`. Có nút chuyển giữa 2 chế độ:

- **Lai (mặc định):** cảnh, nhân vật, quái vẽ ở 480×270 rồi phóng to (pixel sắc cạnh). Ánh sáng, skill, hạt, sương vẽ ở độ phân giải màn hình thật nên mượt và sáng. Hai ảnh tham khảo bạn gửi (skill vòng xoáy xanh lá) dùng cách này.
- **Pixel thuần:** skill cũng vẽ ở 480×270, giống game retro.

### 1.4 Lôi kiếp khác ngồi thiền chỗ nào

Hai cái có chung trạng thái **suy yếu** (đúng như bạn mô tả): đi chậm, nhận thêm sát thương, không dùng skill, chỉ đánh thường được.

- **Ngồi thiền** (tấn thăng các cảnh giới thấp): chỉ có trạng thái suy yếu trong 4 giây. Nguy hiểm đến từ quái xung quanh.
- **Lôi kiếp** (từ Đấu Tông trở lên): giống ngồi thiền nhưng kéo dài 7 giây và có sét đánh xuống. Trước mỗi tia sét có vòng tròn báo trước 0,9 giây. Người chơi phải đi chậm ra khỏi vòng. Trúng thì mất máu, không trúng thì không mất. Sét đánh trúng cả quái, nên có thể dụ quái vào vùng sét. **[CHỜ DUYỆT]** Sống qua lôi kiếp mà không trúng tia nào thì được thưởng thêm (vd +5% máu tối đa cả trận).

---

## 2. Quyết định đã chốt (từ câu trả lời của bạn)

| Mã | Quyết định |
|---|---|
| G1 | Nhiều map, độ khó cao. Trận nhãn / linh mạch ở nhiều chỗ. Quái chui từ đất lên, bơi từ sông ra, đi ra từ rừng, bay trên trời. Người chơi vừa farm lên cấp vừa thủ. Ưu tiên cảm giác spam skill đẹp mắt. Bản đầu làm kiểu (a): trận nhãn ở giữa |
| G2 | 1 đến 4 người; máu, sát thương của quái scale theo số người |
| G3 | 3 đợt đầu là quái dễ để làm quen, sau đó quái trâu hơn, đánh đau hơn, khó đoán hơn. Có quái đi bộ, bơi dưới nước, bay. Khắc chế theo ngũ hành |
| G4 | Vài chục quái mạnh, có đợt đặc biệt rất đông |
| G5 | Đánh thường tự động |
| G6 | 2 bộ phím chỉnh được trong cài đặt: (A) chuột phải di chuyển + Q W E R; (B) WASD di chuyển + J K L để chọn nguyên tố + `;` để thi triển |
| G7 | Camera luôn khóa vào nhân vật |
| G8 | Hết máu thì bò, đồng đội tới cứu; quá thời gian thì chết, hồi sinh sau X giây |
| G9 | Quái không cần theo truyện; tổng hợp phản diện từ nhiều bộ, mình thiết kế để bạn duyệt (mục 6) |
| G10 | Có shop, giết quái rơi tiền. Champion biết luyện đan (Tiêu Viêm, Dược Trần) có nhánh luyện đan: đặt lô đỉnh, chọn đan, đứng gần chờ luyện; đan tự luyện tốt hơn đan mua; luyện xong có đan lôi đánh xuống gây sát thương vùng. Champion khác có cơ chế riêng (Mục Trần kết trận...) |
| S1 | Tổ hợp không tính thứ tự, 10 tổ hợp |
| S2 | Mỗi champion có nguyên tố riêng (Tiêu Viêm: Hỏa + Lôi, Lạc Ly: Thủy, Dược Trần: Hỏa + Băng...) |
| S3 | Nhấn R là thi triển ngay, trừ thể lực và đấu khí. Một số skill có thời gian niệm (Phật Nộ Hỏa Liên), cảnh giới càng cao niệm càng nhanh |
| S4 | Hai thanh: thể lực và mana (tên mana đổi theo truyện: Đấu khí / Nguyên lực / Linh lực) |
| S5 | Level reset mỗi map. Hướng roguelike: 1 map = 3 tầng, qua đủ 3 tầng mới tính là thắng |
| S6 | Bảng cảnh giới 10 bậc × 3 level (tài liệu 01, mục 5.4) |
| S7 | Tấn thăng = trạng thái suy yếu: đi chậm, nhận thêm sát thương, không dùng skill, vẫn đánh thường |
| D1 | Chỉ Tiêu Viêm nhìn thấy và nhặt được dị hỏa. Người khác thấy mờ để báo cho Tiêu Viêm |
| D2 | Nhặt xong dị hỏa vào túi đồ; dùng thì luyện hóa, vào trạng thái suy yếu giống tấn thăng; không có thất bại |
| F1-F3 | Vùng đã khám phá dùng chung cả đội; tầm nhìn không tăng theo cảnh giới; cắm mắt có cooldown, làm ngay từ bản đầu |
| A1 | Mình làm art; nếu chưa đẹp thì mình hướng dẫn bạn dùng tool (mục 7) |
| A2 | 8 hướng |
| A3 | Khi tấn thăng đổi tóc, đổi áo, đổi hào quang (nhân vật vẽ theo từng lớp) |
| T1-T3 | Phaser 4; demo dùng để xem UI và bố cục trước; không cần chơi trên điện thoại |
| L1-L2 | Phi thương mại. Chỉ tiếng Việt, tên skill lấy theo bản dịch nguyên tác |
| UI | Font game, áp dụng quy tắc anti-slop (mục 8) |
| Đồ họa | 2.5D góc nhìn 3/4 giống Vampire Survivors / Sea of Stars. Ánh sáng động, bóng, bloom có nút bật/tắt cho máy yếu hoặc người không quen độ tương phản cao |

---

## 3. Hệ nguyên tố và 3 nút Q/W/E [CHỜ DUYỆT]

Bạn muốn mỗi nút đại diện một chỉ số (sức mạnh, mana, tốc độ...), đồng thời mỗi champion có nguyên tố riêng (Hỏa, Lôi, Thủy, Băng...). Đề xuất gộp lại: **mỗi nút là một "căn nguyên" gồm 3 thông tin: nguyên tố, tài nguyên tiêu hao, chỉ số dùng để tính sát thương.** Mỗi champion tự chọn 3 căn nguyên.

| Champion | Q | W | E |
|---|---|---|---|
| Tiêu Viêm | Hỏa (dị hỏa) · tốn đấu khí · theo linh lực | Lôi (Tam Thiên Lôi Động) · tốn cả hai · theo thân pháp | Thể (Huyền Trọng Xích, nhục thân) · tốn thể lực · theo sức mạnh |
| Lạc Ly (ví dụ sau này) | Thủy | Kiếm | Thân pháp |
| Dược Trần (ví dụ) | Hỏa (Cốt Linh Lãnh Hỏa) | Băng | Hồn lực |

Một skill tốn bao nhiêu thể lực và mana tính từ các viên trong tổ hợp: skill có nhiều viên Thể thì tốn nhiều thể lực, nhiều viên Hỏa thì tốn nhiều đấu khí.

### Khắc chế ngũ hành

Dùng vòng tương khắc gốc, thêm Lôi và Ám:

- Kim khắc Mộc, Mộc khắc Thổ, Thổ khắc Thủy, Thủy khắc Hỏa, Hỏa khắc Kim.
- Lôi khắc Thủy, bị Thổ khắc (sét xuống đất thì tan).
- Ám, Thể, Hỗn hợp: trung tính.
- Đánh vào hệ mình khắc: **×1,3**. Đánh vào hệ khắc mình: **×0,7**.

Hệ quả khi chơi: gặp Thủy Xà (Thủy) thì Hỏa của Tiêu Viêm chỉ còn 70% sát thương, Lôi được 130%. Người chơi phải đổi tổ hợp theo loại quái, nên việc chọn viên Q/W/E có ý nghĩa chiến thuật. Champion cũng có hệ phòng thủ để tính sát thương quái gây ra.

---

## 4. Bấm sai tổ hợp / tổ hợp chưa lĩnh ngộ [CHỜ DUYỆT]

So sánh 3 cách bạn nêu:

| Cách | Vấn đề |
|---|---|
| Ra skill rác tăng sát thương | Người chơi sẽ bấm bừa vì vẫn có lợi, không cần học tổ hợp |
| Phản phệ (tự mất máu) | Đánh co-op có độ trễ mạng, bấm nhầm một lần giữa đám đông có thể chết; quá phạt |
| **Khí loạn (chọn cách này)** | 3 viên nguyên tố vỡ, 1,2 giây không thi triển được, không mất thể lực/mana, có hiệu ứng khói và chữ "Khí loạn". Bấm bừa không được gì, nhưng bấm nhầm thì chỉ mất 1 nhịp |

Thêm 2 điểm để giảm bấm nhầm: HUD hiện sẵn tên skill tương ứng với 3 viên đang giữ trước khi nhấn R; sau khi thi triển thì 3 viên vẫn giữ nguyên (giống Invoker), nên muốn dùng lại skill đó chỉ cần nhấn R.

---

## 5. Danh sách skill Tiêu Viêm (bản nháp để bạn sửa)

| Tổ hợp | Skill | Hệ | Mở ở cảnh giới | Hiệu ứng |
|---|---|---|---|---|
| EEE | Bát Cực Băng | Thể | Đấu Giả | 3 lớp chấn động quanh thân, đẩy lùi |
| QQE | Diễm Phân Phệ Lãng Xích | Hỏa | Đấu Giả | Sóng lửa hình quạt bay về phía chuột |
| WWW | Tam Thiên Lôi Động | Lôi | Đấu Giả | Lướt theo hướng chuột, để lại vệt sét, miễn sát thương 0,25 giây |
| WEE | Hấp Chưởng | Thể | Đấu Sư | Hút quái phía trước về sát người |
| QEE | Huyền Trọng Xích | Thể | Đại Đấu Sư | Quét thước một vòng, hất văng |
| QQQ | Phật Nộ Hỏa Liên | Hỏa | Đấu Linh | Niệm 1,6 giây (giảm theo cảnh giới), ném hỏa liên nổ vùng lớn; mỗi dị hỏa đã luyện hóa thêm 1 tầng cánh sen mang màu của dị hỏa đó |
| QQW | Thiên Hỏa Tam Huyền Biến | Hỏa | Đấu Linh | 8 giây tăng 50% sát thương, tốn 8% máu |
| QWW | Tử Vân Dực | Lôi | Đấu Vương | Mọc cánh 5 giây: chạy nhanh, bay qua sông |
| QWE | Đế Ấn Quyết | Hỗn hợp | Đấu Tông | Ấn quyết giáng xuống vùng chỉ định, choáng 1 giây |
| WWE | Đại Thiên Tạo Hóa Chưởng | Lôi | Đấu Thánh | Bàn tay khổng lồ đẩy xuyên hàng quái |

Skill tree mỗi level cho 1 điểm, dùng vào 3 việc: lĩnh ngộ skill (bắt buộc mới dùng được), tăng bậc skill (tối đa 3 bậc), tăng bậc căn nguyên Q/W/E (mọi skill chứa viên đó mạnh lên).

Màu skill phụ thuộc 2 thứ: **cảnh giới** quyết định kích thước, độ sáng và hào quang; **dị hỏa đã luyện hóa** quyết định màu lửa (luyện Thanh Liên Địa Tâm Hỏa xong thì lửa chuyển xanh ngọc).

---

## 6. Quái (bản nháp để duyệt) [CHỜ DUYỆT]

Tên tự đặt, lấy cảm hứng từ phản diện các bộ truyện, không dùng tên riêng của nhân vật trong truyện.

| Quái | Hệ | Xuất hiện từ | Vai trò |
|---|---|---|---|
| Thiết Giáp Lang | Kim | Rừng | Chạy nhanh theo bầy; Hỏa khắc |
| Thủy Xà | Thủy | Sông | Bơi dưới nước, lên bờ chậm; Lôi khắc, kháng Hỏa |
| Thạch Giáp Thú | Thổ | Chui từ đất (có vết nứt báo trước 1,2 giây) | Trâu, chậm, kháng Lôi |
| Huyết Bức | Ám | Bay từ mép bản đồ | Bay qua địa hình, ít máu |
| Hồn Nô (đợt sau) | Ám | Xuyên tường | Hút đấu khí người chơi (gợi ý từ Hồn tộc - Đấu Phá) |
| Dị Ma Binh (đợt sau) | Ám | Khe nứt không gian | Ký sinh, chết thì tách thành 2 con nhỏ (gợi ý từ Dị Ma - Vũ Động Càn Khôn) |
| Tà Tộc Thống Lĩnh (boss tầng 3) | Ám | Cổng tà khí | Gọi quái, tạo vùng tà khí làm giảm hồi đấu khí (gợi ý từ Vực Ngoại Tà Tộc - Đại Chúa Tể) |
| Huyết Hải Giao (boss tầng 2) | Thủy | Sông | Cuộn sóng quét bờ sông |
| Thạch Ma Viên (boss tầng 1) | Thổ | Đất | Đập đất tạo sóng chấn, ném đá |

---

## 6b. Roguelike 3 tầng: level có reset từng tầng không [CHỜ DUYỆT]

Câu "mỗi tầng reset hết" có 2 cách hiểu:

- (a) **Reset map, giữ nhân vật:** level, skill, đan dược giữ qua 3 tầng; mỗi tầng có map, trận nhãn, quái mới. Tầng 1 lên khoảng cấp 1-10, tầng 2 khoảng 11-20, tầng 3 khoảng 21-30. Giữa các tầng: mở shop và chọn 1 trong 3 kỳ ngộ (buff ngẫu nhiên kiểu roguelike).
- (b) **Reset cả nhân vật:** mỗi tầng chơi lại từ cấp 1. Hệ quả: không bao giờ thấy được cảnh giới cao và skill cuối, vì một tầng ~8 phút không đủ để lên cấp 30.

Mình đề xuất (a).

---

## 7. Art: người khác làm bằng cách nào, mình làm thế nào

Quy trình mà những người làm game web có art đẹp bằng AI hay dùng (2026):

1. **Concept**: dùng AI tạo ảnh (ChatGPT, Gemini, Midjourney) để chốt ngoại hình và bảng màu. Bạn làm được bước này.
2. **Sprite pixel + 8 hướng**: [PixelLab](https://www.pixellab.ai/docs/tools/create-8-rotations-pro) tạo một lần đủ 8 hướng nhìn của nhân vật, rồi tạo animation từ skeleton hoặc mô tả. Đây là tool chuyên cho pixel art game, ra kết quả đồng nhất hơn các tool tạo ảnh chung. Có phí theo tháng, giá cần kiểm tra lại.
3. **Dọn pixel**: chỉnh tay bằng Aseprite (~20 USD) hoặc Pixelorama / LibreSprite (miễn phí). Khóa chung một bảng màu cho cả game để các asset trông đồng nhất.
4. **Ghép vào game**: mình làm phần này: ánh sáng, normal map, hạt, shader, chia lớp tóc/áo/hào quang.

Phần mình làm được ngay mà không cần tool: **toàn bộ hiệu ứng skill, ánh sáng, sương, hạt, nước, UI** (đều là code). Map và nhân vật trong demo được vẽ từng pixel bằng code. Kết quả đủ để thử bố cục nhưng sẽ không đạt mức Sea of Stars. Muốn nhân vật đạt mức đó thì cần bước 1 + 2 ở trên. Khi bạn có ảnh concept, gửi mình để mình viết prompt cho PixelLab và tách lớp tóc/áo/hào quang.

---

## 8. Quy tắc UI (áp dụng anti-slop)

Đọc định hướng: HUD game hành động co-op cho người chơi tu tiên, phong cách pixel 2.5D, ENERGY 2 / RHYTHM 2 / MOTION 2.

| Quyết định | Lý do (1 dòng) |
|---|---|
| Font tiêu đề **Grenze** | Serif nét cắt sắc, đọc ra chất cổ phong / võ hiệp, có đủ dấu tiếng Việt |
| Font số và chữ nhỏ **Handjet** | Nét dạng ô pixel, hợp với cảnh pixel; là một trong số ít font pixel trên Google Fonts có bộ ký tự tiếng Việt (đã kiểm tra: Pixelify Sans, Silkscreen, Jersey không có) |
| Nền panel mực tím đen, chữ màu giấy cũ | Panel phải lùi về sau cảnh game; dùng màu giấy thay vì trắng tinh để giảm chói khi chơi lâu |
| Màu chỉ dùng để mã hóa ý nghĩa: Hỏa cam, Lôi tím, Thể vàng đất, máu đỏ, đấu khí lam | Người chơi nhận ra nguyên tố bằng màu trong lúc đánh nhau; không có màu nào chỉ để trang trí |
| Góc panel cắt vát, không bo tròn | Gợi hình ngọc giản / thẻ bài cổ, khác với UI bo tròn mặc định |
| Glow chỉ có trên viên nguyên tố và skill | Đó là thứ người chơi cần nhìn trong lúc đánh; mọi chỗ khác không có glow |
| Không dùng dấu gạch ngang dài, không dùng icon kiểu Lucide | Theo quy tắc anti-slop; ô skill hiển thị chữ tổ hợp (QQE) thay cho icon |
| Mọi nút trong HUD đều hoạt động và dùng được bằng bàn phím | Quy tắc C-2 và R-32 |
