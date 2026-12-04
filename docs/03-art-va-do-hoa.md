# Art và đồ họa: đạt mức The Lamp Keeper bằng cách nào

Ngày: 2026-12-04. Tham chiếu: https://lamp-keeper.teahuynam2003.workers.dev/

## 1. The Lamp Keeper được làm thế nào (đọc từ trang)

| Thứ | Quan sát |
|---|---|
| Engine | Godot export web: `index.wasm` ~39,5 MB (tải về 9,7 MB gzip) + `index.pck` 14,7 MB chứa asset |
| Host | Cloudflare Workers; phòng chơi chung host cùng chỗ với trang (theo comment trong `index.html`) |
| Tải lần đầu | ~25 MB |
| Nhân vật | Sprite PNG vẽ sẵn (theo bạn là làm bằng AI), cao khoảng 40-48 px ở độ phân giải gốc, có viền tối, đổ bóng theo khối |

Vẻ đẹp của trang đến từ 2 nhóm, cần tách ra vì cách làm khác nhau:

**A. Asset (sprite, cây, cảnh):** chi tiết từng pixel, bảng màu hẹp, có viền. Phải vẽ hoặc sinh bằng AI. Code không thay được.

**B. Không khí (code + shader):**
1. Bảng màu thống nhất: mọi thứ cùng ngả xanh ngọc, chỉ ánh đèn là màu ấm.
2. Nhiều lớp chiều sâu: cây xa nhạt và mờ, cây gần đậm.
3. Sương mờ thành dải ngang, không phải chấm tròn.
4. Quầng sáng (bloom) quanh đèn và đom đóm.
5. Bóng mềm hình elip dưới chân nhân vật.
6. Cỏ tiền cảnh che một phần nhân vật.
7. Viền tối quanh mép màn hình.

## 2. Demo đã thêm phần B

| Kỹ thuật | Cách làm trong `demo/index.html` | Tắt ở đâu |
|---|---|---|
| Bảng màu | Cỏ, cây, đá chuyển sang xanh ngọc và xám ngả xanh; đá tối đi để không lấn át | không |
| Chỉnh màu | Phủ `soft-light` màu `#2f6b5c` 42% lên toàn màn hình | Cài đặt → Chỉnh màu, viền tối |
| Viền tối | Gradient tròn, tính lại khi đổi cỡ cửa sổ | như trên |
| Bóng mây trôi | Texture noise lát liền mạch (chu kỳ 4/8/16 ô), trôi chậm trên mặt đất | Phát sáng, sương |
| Sương 2 lớp | Cùng texture, blend `screen`, lớp trên trôi lệch camera 8-20% để có chiều sâu | như trên |
| Tia nắng | 5 dải gradient chéo, blend cộng, yếu dần về đêm | như trên |
| Bloom | Mỗi nguồn sáng vẽ thêm một quầng rộng ×1,15 ở độ phân giải màn hình | như trên |
| Cỏ đung đưa | ~1000 bụi cỏ vẽ mỗi khung, ngọn lệch theo sóng gió chạy theo trục x | không |
| Bóng mềm | Sprite gradient elip thay cho khối pixel | không |
| Viền sprite | Viền tối 1 px quanh nhân vật và quái; tính một lần cho mỗi khung hình rồi cache | không |

## 3. Phần A: đường đi cho asset

Đã thử: tool `generate_sprites` có sẵn trong phiên này báo `no access — add credits or a subscription (balance 0)`, tức là dịch vụ trả phí, tài khoản chưa có credit.

Các đường còn lại, theo chi phí:

| Cách | Chi phí | Ai làm |
|---|---|---|
| **(1) Bạn sinh ảnh bằng ChatGPT / Gemini → mình viết script xử lý** | Miễn phí nếu bạn đã có tài khoản | Bạn chạy prompt mình viết; mình viết script Python: xóa nền, thu nhỏ về đúng cỡ pixel, ép về bảng màu chung, thêm viền, cắt sprite sheet |
| (2) PixelLab | Trả phí theo tháng (giá cần kiểm tra) | Ra đủ 8 hướng nhất quán hơn (1) |
| (3) Nạp credit cho tool sinh art trong phiên này | Trả phí | Mình gọi trực tiếp, không cần bạn làm gì |
| (4) Mình vẽ pixel bằng code | Miễn phí | Mức như demo hiện tại, không đạt Lamp Keeper |

Đề xuất bắt đầu với (1). Nếu không giữ được sự nhất quán giữa 8 hướng thì chuyển sang (2).

### Prompt mẫu cho (1)

Mỗi ảnh một hàng 8 hướng, nền magenta đặc để script tách nền chính xác:

```
Pixel art sprite sheet for a 3/4 top-down action RPG in the style of Sea of Stars.
A young male cultivator: spiky black hair, black robe with crimson trim and belt,
a huge black iron ruler-shaped heavy blade strapped diagonally on his back.
8 poses in one row, facing: south, south-east, east, north-east, north, north-west, west, south-west.
Same proportions in every pose, character about 48 pixels tall, limited palette (max 24 colors),
dark 1-pixel outline, soft top-left lighting. Flat solid #FF00FF background, no ground shadow, no text.
```

Đổi dòng mô tả trang phục cho 4 bậc cảnh giới (áo vải nâu → hắc bào viền đỏ → hắc bào viền vàng + áo choàng đỏ sẫm → bạch bào viền vàng + phát quan). Theo A3, mỗi bậc là một bộ sprite đầy đủ; tách lớp tóc/áo/hào quang bằng AI rất khó giữ khớp từng pixel, nên hào quang làm bằng code, tóc và áo nằm trong sprite.

Animation đi bộ (4 khung × 8 hướng) làm sau khi chốt được hình tĩnh.

## 4. Engine: Lamp Keeper làm bằng Godot, có nên đổi không

Lý do chọn Phaser là để server (Durable Object, chỉ chạy JS/TS) dùng chung code logic trận với client. Lamp Keeper cho thấy còn một cách khác:

- **Host làm chủ:** trình duyệt của một người chơi chạy toàn bộ logic trận; Durable Object chỉ chuyển tiếp tin nhắn giữa các người chơi, không chạy logic. Client Godot dùng được, không phải viết logic 2 lần.
- Hệ quả: host thoát thì trận dừng (hoặc phải chuyển host); host có thể gian lận (không đáng lo khi chơi với bạn bè); người không phải host bị trễ thêm một chặng mạng.

| | Phaser 4 + server làm chủ | Godot + host làm chủ |
|---|---|---|
| Đạt đồ họa kiểu Lamp Keeper | Làm được, phải tự viết shader ánh sáng, bloom | Có sẵn Light2D, bóng, particle editor, shader editor |
| Tải lần đầu | ~2 MB + asset | ~10 MB engine + asset (Lamp Keeper: ~25 MB) |
| Logic trận | Viết 1 lần, chạy cả server | Viết 1 lần (GDScript), chạy ở máy host |
| Host thoát | Trận vẫn chạy | Trận dừng / chuyển host |
| Particle trên web | Ổn định | GPUParticles2D có lỗi giật lần đầu trên web; dùng CPUParticles2D |

Cần bạn quyết định lại mục này. Khi đã chốt, ghi vào DECISIONS.md.
