# Prompt cho ChatGPT vẽ sprite nhân vật

Gửi kèm ảnh `art/tieu-viem/0/anh-mau-base.png` ở mọi lượt, để GPT giữ đúng mặt, tóc, áo và thước.
Prompt viết tiếng Anh vì model ảnh của GPT bám theo tiếng Anh sát hơn.

Cách dùng:
- Làm theo thứ tự bước 1 → 3, trong cùng một cuộc chat.
- Bước 1 chốt nhân vật; các bước sau gọi lại nó bằng "the locked character".
- Mỗi lượt chỉ xin một bộ động tác.

Thông số chung so với lần thử trước:

| | Lần thử trước | Bây giờ |
|---|---|---|
| Chiều cao nhân vật | 64 pixel art | 96 pixel art, pixel 4×4 |
| Số màu | 24 | 32, đổ bóng đổi sắc độ (hue shift) |
| Bố cục sheet | 1 hàng × 6 khung | 2 hàng × 3 khung, ô vuông 512×512 |
| Mắt | không ghi | ghi rõ lòng trắng, tròng, điểm sáng |

Ảnh 1536×1024 xếp vừa 2×3 ô 512×512. Nhân vật cao 96 × 4 = 384 px.

Vũ khí là Huyền Trọng Xích: tấm đá sắt khổng lồ, dài bằng người, rộng khoảng 1/4 chiều dài, mặt đá tím xám nhiều mảng góc cạnh, mạng vân đỏ cam phân nhánh từ lõi vàng ở chuôi. Ảnh tham chiếu gửi kèm làm ảnh thứ hai: `huyen-trong-xich-moi.png` khi đã làm lại base, trước đó dùng `huyen-trong-xich-mau.png`. Prompt ghi rõ "NOT a sword, NOT a wooden stick" vì lần đầu GPT vẽ thành kiếm, lần sau thành thanh gỗ.

## Làm lại ảnh base (nhân vật + Huyền Trọng Xích mới)

Làm khi còn quota, trước khi làm combo. Có 2 lượt trong cùng một chat. Kết quả của lượt 2 thay cho
`anh-mau-base.png` trong mọi prompt bên dưới.

Thước mới (ý tưởng: `art/tieu-viem/0/y-tuong-thuoc.png`):
- Tấm đá sắt khổng lồ, dài bằng chiều cao người, rộng khoảng 1/4 chiều dài, đầu xa hơi rộng hơn đầu chuôi.
- Mặt đá tím xám ghép từ nhiều mảng góc cạnh như đá bazan nứt.
- Mạng vân đỏ cam phát sáng phân nhánh từ một lõi vàng ở chuôi.

Prompt chỉ tả các đặc điểm này. Không gửi ảnh ý tưởng cho GPT chép lại, để vũ khí là thiết kế riêng của game.

### Lượt 1: vẽ riêng cây thước

Không kèm ảnh.
```
Draw ONE 1024x1024 image: a pixel art game weapon sprite, shown twice side by side:
left, lying flat and horizontal (side view); right, held diagonally at 45 degrees (3/4 view).

Weapon "Huyen Trong Xich": a colossal stone-iron RULER, NOT a sword, NOT a club, NOT a wooden stick.
- a long, thick, slightly flattened slab, width about 1/4 of its length, a little wider at the far end
  than at the handle; the far end is blunt and irregular, no point
- rough rocky edges, slightly uneven, like a slab broken out of a cliff
- surface: dark purple-grey rock made of many small angular faceted plates, like cracked basalt or scales,
  each plate with a lighter top-left edge and a darker bottom edge
- a network of glowing red-orange veins over the whole slab, branching like lava rivers or leaf veins:
  thick main veins run from the handle to the far end and split into thinner branches;
  a bright yellow-orange core where the veins meet the handle
- very short dark handle with a metal collar
- it looks heavy enough to crush a boulder

Style: hand-crafted pixel art on a square grid, each art pixel = 4x4 image pixels, the weapon about
120 art pixels long; 32 colors, hue-shifted shading, light from top-left; dark outline; veins drawn as
solid bright pixels with a 1-pixel darker red border, no soft glow halo; clean pixel clusters,
no stray pixels, no noise, no blur, no gradients; transparent background (PNG with alpha), no text.
```

Lưu ảnh đạt thành `art/tieu-viem/0/huyen-trong-xich-moi.png`. Nếu vân sáng ra mờ hoặc nhòe, gửi:
`Make the veins crisper: solid bright pixels, 1-2 pixels wide, no glow blur.`

### Lượt 2: nhân vật cầm thước

Kèm 2 ảnh, đúng thứ tự: `anh-mau-base.png` (nhân vật), rồi ảnh thước vừa có (vũ khí).
```
Two attached images: the first is the exact character reference, the second is the exact weapon
reference. Draw ONE 1024x1024 image: the character holding this weapon, idle battle stance,
full body, centered, empty space around.

Character:
- young female warrior, chibi proportions, head about 1/3 of total height
- brown high ponytail with a red hair tie, loose bangs framing the face
- eyes: large anime eyes with a clearly visible WHITE sclera, dark brown iris, black pupil,
  one 1-pixel white highlight (sclera at least 2 art pixels wide)
- black and red layered robe, grey metal shoulder and chest plates, red sash at the waist

Weapon: exactly the weapon from the second image, same purple-grey faceted rock, same branching
red-orange veins and bright core at the handle. Its length is about equal to her full height and it is
far too big for her size: she holds it with one hand on the handle, the slab resting diagonally with
the far end on the ground at the screen-right, in front of her feet.

Pose: feet apart, knees slightly bent, facing screen-right in 3/4 view (down-right), free hand in a fist,
calm confident expression.

Style: hand-crafted pixel art on a square grid, each art pixel = exactly 4x4 image pixels, character
96 art pixels tall; 32 colors, hue-shifted shading (shadows toward purple, highlights toward warm
yellow), 3 tones per material, light from top-left; dark outline on the outer silhouette, inner lines in a
darker shade of the local color, 1-pixel bright rim light on metal edges; clean pixel clusters, no stray
pixels, no noise, no dithering, no anti-aliasing, no blur, no gradients; transparent background
(PNG with alpha), no ground, no shadow, no text.
```

Lưu ảnh đạt thành `art/tieu-viem/0/anh-mau-base-2.png`. Từ đó về sau, các prompt bên dưới dùng:
- `anh-mau-base-2.png` thay cho `anh-mau-base.png`;
- `huyen-trong-xich-moi.png` thay cho `huyen-trong-xich-mau.png`.

## Combo 3 đòn đánh thường (3 lượt, cùng một chat)

Mỗi đòn một ảnh. Gửi 3 prompt dưới đây lần lượt trong cùng một chat. Lượt 1 kèm 2 ảnh, đúng thứ tự: `anh-mau-base.png` rồi `huyen-trong-xich-mau.png` (thước cắt riêng từ ảnh mẫu).
Lượt 2 và 3 kèm ảnh GPT vừa trả ở lượt trước và `huyen-trong-xich-mau.png`.

Tư thế cuối của đòn trước là tư thế đầu của đòn sau, nên 3 đòn nối liền:

| Đòn | Kiểu chém | Thước bắt đầu | Thước kết thúc | Số khung |
|---|---|---|---|---|
| 1 | quét ngang | thấp, bên phải màn hình | ngang hông, duỗi về bên phải | 4 |
| 2 | hất chéo lên | ngang hông bên phải | sau đầu, chĩa sang trái | 4 |
| 3 | bổ từ trên xuống, đòn kết | sau đầu bên trái | đập đất trước mặt bên phải, rồi về thế thủ | 6 |

Đòn 1 và 2 ngắn, nhịp nhanh; đòn 3 có thêm khung bật nhảy và khung giữ lúc chạm đất.

### Lượt 1: đòn 1, quét ngang

```
Two attached images: the first is the exact character reference, the second is the exact weapon
reference. Draw ONE 1024x1024 image: a pixel art sprite
sheet of 4 frames, 2 rows x 2 columns, each frame in an equal 512x512 cell, read left to right, top row
first. Same character, same spot, feet on the same baseline, same body size in every cell.
No cell borders, no numbers.

Character (identical in every frame, and in every later image of this chat):
- young female warrior, chibi proportions, head about 1/3 of total height
- brown high ponytail with a red hair tie, loose bangs framing the face
- eyes: large anime eyes with a clearly visible WHITE sclera, dark brown iris, black pupil,
  one 1-pixel white highlight (sclera at least 2 art pixels wide)
- black and red layered robe, grey metal shoulder and chest plates, red sash at the waist
- weapon "Huyen Trong Xich": a colossal stone-iron RULER, NOT a sword, NOT a club, NOT a wooden stick.
  A long, thick, slightly flattened slab, length about equal to her full height, width about 1/4 of its
  length, a little wider at the far end than at the handle. The far end is blunt and irregular, no point.
  Edges are rough and rocky, slightly uneven, like a slab broken out of a cliff.
  Surface: dark purple-grey rock made of many small angular faceted plates, like cracked basalt or scales,
  each plate with a lighter top-left edge and a darker bottom edge.
  Glow: a network of glowing red-orange veins covers the whole slab, branching like lava rivers or leaf
  veins: thick main veins run from the handle toward the far end and split into thinner branches;
  a bright yellow-orange core where the veins meet the handle.
  Very short dark handle with a metal collar, mostly hidden in her fist. It looks heavy enough to crush a
  boulder. Only one weapon. It keeps this size, thickness, rock texture and vein pattern in every frame.

Style (for every image in this chat):
- hand-crafted pixel art on a square grid, each art pixel = exactly 4x4 image pixels,
  character 96 art pixels tall
- 32 colors, hue-shifted shading (shadows toward purple, highlights toward warm yellow),
  3 tones per material, light from top-left
- dark outline on the outer silhouette, inner lines in a darker shade of the local color,
  1-pixel bright rim light on metal edges
- clean pixel clusters, no stray pixels, no noise, no dithering, no anti-aliasing, no blur, no gradients
- same outfit shape in every frame, the robe does not flare out or grow
- 3/4 view facing down-right
- transparent background (PNG with alpha), no ground, no shadow, no text

Motion: combo attack 1 of 3, a fast horizontal sweep at waist height. All directions are SCREEN
directions (left/right of the image). She faces screen-right.
1. Wind-up: torso twisted back, the ruler pulled back to the screen-left at waist height, held flat.
2. Sweep: the ruler swinging horizontally in front of her body, halfway from screen-left to screen-right.
   A flat horizontal slash trail at waist height behind the ruler: white core, pale orange edge,
   hard pixel edges, thickest at the ruler.
3. Follow-through: the ruler fully extended to the screen-right at waist height, held flat, arms straight,
   torso turned toward screen-right, front foot planted. Trail fading.
4. End pose: the same as frame 3 but settled, knees bent, ready for the next attack. No trail.
```

### Lượt 2: đòn 2, hất chéo lên

```
Same character, same style, same size and same baseline as the previous image. The weapon must match
the attached weapon reference: colossal purple-grey faceted rock slab, branching glowing red-orange
veins from a bright core at the handle, length about her full height, width about 1/4 of its length.
Draw ONE 1024x1024 image: 4 frames, 2 rows x 2 columns, 512x512 cells, read left to right, top row first.

Motion: combo attack 2 of 3, a rising diagonal backhand. It starts from the end pose of attack 1
(ruler extended to the screen-right at waist height). Screen directions, she faces screen-right.
1. Dip: knees bend lower, the ruler drops low on the screen-right, its flat end close to the ground.
2. Rise: the ruler swinging up diagonally across her body, pointing up-right, halfway up.
   A diagonal slash trail from low screen-right rising upward: white core, pale orange edge,
   hard pixel edges, thickest at the ruler.
3. Follow-through: the ruler high above her head, pointing up and toward screen-left, body stretched,
   back heel lifted. Trail arcs over her head and fades.
4. End pose: the ruler behind her head, held flat and pointing screen-left, both hands on the handle,
   back arched, weight on the back foot. No trail. This is the wind-up for attack 3.
```

### Lượt 3: đòn 3, bổ xuống (đòn kết)

```
Same character, same style, same size and same baseline as the previous images. The weapon must match
the attached weapon reference: colossal purple-grey faceted rock slab, branching glowing red-orange
veins from a bright core at the handle, length about her full height, width about 1/4 of its length.
Draw ONE 1536x1024 image: 6 frames, 2 rows x 3 columns, 512x512 cells, read left to right, top row first.

Motion: combo attack 3 of 3, the finisher, a heavy overhead chop. It starts from the end pose of
attack 2 (ruler behind her head pointing screen-left). Screen directions, she faces screen-right.
1. Coil: same as the end pose of attack 2, but deeper: knees bent low, the ruler pulled further back.
2. Hop: a small jump, both feet just off the baseline, body rising, the ruler still behind her head.
3. Chop: coming down, front foot reaching toward screen-right, arms forward, the ruler above and in
   front of her pointing up-right. A thick crescent slash trail from behind her head (screen-left),
   over her head, to the end of the ruler (screen-right); white core, pale orange edge, hard pixel edges.
4. Impact: the ruler slammed flat on the ground in front of her on the screen-right, body low,
   a burst of pixel dust and rock chips, short ground cracks where it hits.
5. Impact hold: same pose as frame 4, the dust cloud larger and the rock chips higher, trail gone.
6. Recover: body rises, the ruler low on the screen-right, back to her ready stance.
```

Sau khi có 3 ảnh, xử lý từng ảnh:
```
python3 tools/art/gpt_sheet.py art/tieu-viem/0/gpt/combo-1.png --block 6 --hold 2,1,2,3
python3 tools/art/gpt_sheet.py art/tieu-viem/0/gpt/combo-2.png --block 6 --hold 2,1,2,3
python3 tools/art/gpt_sheet.py art/tieu-viem/0/gpt/combo-3.png --block 6 --hold 3,2,1,3,3,3
```
Mình sẽ ghép 3 đòn thành một GIF liền nhau để xem nhịp cả combo.

## Prompt test đòn chém đơn (1 lượt, gộp nhân vật + đòn chém)

Dùng khi chỉ thử một lần. Dán vào chat mới, kèm ảnh `anh-mau-base.png`.

```
Two attached images: the first is the exact character reference, the second is the exact weapon
reference. Draw ONE 1536x1024 image: a
pixel art sprite sheet of 6 frames, 2 rows x 3 columns, each frame in an equal 512x512 cell,
read left to right, top row first. Same character, same spot, feet on the same baseline, same body size
in every cell. No cell borders, no numbers.

Character (identical in every frame):
- young female warrior, chibi proportions, head about 1/3 of total height
- brown high ponytail with a red hair tie, loose bangs framing the face
- eyes: large anime eyes with a clearly visible WHITE sclera, dark brown iris, black pupil,
  one 1-pixel white highlight (sclera at least 2 art pixels wide)
- black and red layered robe, grey metal shoulder and chest plates, red sash at the waist
- weapon "Huyen Trong Xich": a colossal stone-iron RULER, NOT a sword, NOT a club, NOT a wooden stick.
  A long, thick, slightly flattened slab, length about equal to her full height, width about 1/4 of its
  length, a little wider at the far end than at the handle. The far end is blunt and irregular, no point.
  Edges are rough and rocky, slightly uneven, like a slab broken out of a cliff.
  Surface: dark purple-grey rock made of many small angular faceted plates, like cracked basalt or scales,
  each plate with a lighter top-left edge and a darker bottom edge.
  Glow: a network of glowing red-orange veins covers the whole slab, branching like lava rivers or leaf
  veins: thick main veins run from the handle toward the far end and split into thinner branches;
  a bright yellow-orange core where the veins meet the handle.
  Very short dark handle with a metal collar, mostly hidden in her fist. It looks heavy enough to crush a
  boulder. Only one weapon. It keeps this size, thickness, rock texture and vein pattern in every frame.

Motion: a forward overhead chop. All directions are SCREEN directions (left/right of the image).
She faces screen-right. The ruler travels from BEHIND her (screen-left) over her head and down
IN FRONT of her (screen-right). The ruler never ends on the screen-left side.
1. Ready: knees bent, ruler low on the screen-right, its flat end near the ground.
2. Lift: ruler raised up and back over her shoulder, ruler pointing up and toward screen-left. Face visible.
3. Coil: ruler fully behind her head, ruler horizontal pointing screen-left, both hands, back arched,
   weight on the back foot.
4. Chop: front foot steps toward screen-right, arms forward, ruler above and in front of her pointing
   up-right. Crescent slash trail from behind her head (screen-left), over her head, to the end of the ruler
   (screen-right); thickest at the ruler. White core, pale orange edge, hard pixel edges.
5. Impact: ruler slammed down low in front of her on the screen-right, its flat end on the ground, body low,
   pixel dust and rock chips where it hits.
6. Recover: body rises, ruler low on the screen-right, back to the frame 1 pose.

The ruler keeps its colossal size, rock texture and vein pattern in every frame, even at an angle.

Style:
- hand-crafted pixel art on a square grid, each art pixel = exactly 4x4 image pixels,
  character 96 art pixels tall
- 32 colors, hue-shifted shading (shadows toward purple, highlights toward warm yellow),
  3 tones per material, light from top-left
- dark outline on the outer silhouette, inner lines in a darker shade of the local color,
  1-pixel bright rim light on metal edges
- clean pixel clusters, no stray pixels, no noise, no dithering, no anti-aliasing, no blur, no gradients
- same outfit shape in every frame, the robe does not flare out or grow
- 3/4 view facing down-right
- transparent background (PNG with alpha), no ground, no shadow, no text
```

## Bước 1: chốt nhân vật (1 lần)

```
Two attached images: the first is the exact character reference, the second is the exact weapon
reference. Redraw the same character as a high quality
pixel art game sprite. This is "the locked character" for every image in this chat.

Character (keep identical in every later image):
- young female warrior, chibi proportions, head about 1/3 of total height
- brown high ponytail with a red hair tie, loose bangs framing the face
- eyes: large anime eyes, each eye has a WHITE sclera on the outer side, a dark brown iris,
  a black pupil and one 1-pixel white highlight. The white of the eye must be clearly visible.
- black and red layered robe, grey metal shoulder and chest plates, red sash at the waist
- weapon "Huyen Trong Xich": a colossal stone-iron RULER, NOT a sword, NOT a club, NOT a wooden stick.
  A long, thick, slightly flattened slab, length about equal to her full height, width about 1/4 of its
  length, a little wider at the far end than at the handle. The far end is blunt and irregular, no point.
  Edges are rough and rocky, slightly uneven, like a slab broken out of a cliff.
  Surface: dark purple-grey rock made of many small angular faceted plates, like cracked basalt or scales,
  each plate with a lighter top-left edge and a darker bottom edge.
  Glow: a network of glowing red-orange veins covers the whole slab, branching like lava rivers or leaf
  veins: thick main veins run from the handle toward the far end and split into thinner branches;
  a bright yellow-orange core where the veins meet the handle.
  Very short dark handle with a metal collar, mostly hidden in her fist. It looks heavy enough to crush a
  boulder. Only one weapon. It keeps this size, thickness, rock texture and vein pattern in every frame.

Style rules (apply to every image in this chat):
- hand-crafted pixel art, every pixel aligned to a square grid, each art pixel = exactly 4x4 image pixels
- character exactly 96 art pixels tall (384 image pixels)
- 32-color palette, hue-shifted shading: shadows shift toward purple/blue, highlights toward warm yellow
- 3 shading tones per material (cloth, metal, skin, hair), light from top-left
- clean pixel clusters, no single stray pixels, no noise, no dithering inside shapes
- dark outline (#1a1014) on the outer silhouette; inner lines use a darker shade of the local color
- metal plates get a 1-pixel bright rim light on the top-left edge
- no anti-aliasing, no blur, no gradients, no soft glow halo, no motion blur
- transparent background (PNG with alpha), no background color, no ground, no shadow, no text
- 3/4 view facing down-right

Output: one 1024x1024 image, the locked character in idle pose, centered, full body, empty space around.
```

Kiểm tra trước khi sang bước 2: mắt có lòng trắng, thước dài bằng người. Nếu chưa đạt, gửi:
`Fix only the eyes: add a clear white sclera beside each iris and a 1-pixel white highlight. Keep everything else unchanged.`

## Bước 2: đòn chém, 6 khung

```
The locked character, same style rules. Draw ONE 1536x1024 image: a sprite sheet of 6 frames in
2 rows x 3 columns, each frame in an equal 512x512 cell, read left to right, top row first.
The character stands in the same spot in every cell, feet on the same baseline, same body size.
No cell borders, no numbers.

All directions below are SCREEN directions (left/right of the image), not the character's own left/right.
The character faces screen-right (3/4 view, down-right). The slash is a forward overhead chop:
the ruler travels from BEHIND her (screen-left) over her head and down IN FRONT of her (screen-right).
The ruler never ends on the screen-left side.

1. Ready: knees bent, ruler held low on the screen-right side, flat end near the ground on the screen-right.
2. Lift: ruler raised up and back over her shoulder, ruler pointing up and toward screen-left. Face visible.
3. Coil (peak): ruler fully behind her head, ruler horizontal pointing screen-left, both hands on the hilt,
   back arched, weight on the back foot. This is the strongest anticipation pose.
4. Chop: front foot steps toward screen-right, arms extended forward, ruler above and in front of her
   pointing up-right, halfway through the swing. Crescent slash trail: starts behind her head on the
   screen-left, arcs over the top of her head, ends at the end of the ruler on the screen-right; thickest at the
   ruler, thinning toward the start. Pixel art trail, white core, pale orange edge, 3 tones, hard edges.
5. Impact: ruler slammed down low in FRONT of her on the screen-right, flat end touching the ground on the
   screen-right, body low and leaning toward screen-right, pixel dust and rock chips where it hits.
   The end of the trail fades here.
6. Recover: body rises, ruler still on the screen-right, back to the ready pose of frame 1.

Character rules:
- same outfit shape in every frame, the robe does not flare out or grow
- same head size, same eyes with white sclera, same ruler length and rectangular shape, only one ruler
- poses are strong and readable as silhouettes; arms and ruler never hide the face except frame 5
```

Sửa từng khung (không xin vẽ lại cả sheet):
`Only redraw frame 4: the ruler is above and in front of her pointing up-right, halfway between frame 3 (behind her head, pointing screen-left) and frame 5 (low on the screen-right). Keep all other frames unchanged.`

## Bước 3: các bộ khác (mỗi bộ một lượt)

Mỗi bộ dùng câu mở đầu sau, rồi thêm phần mô tả khung của bộ đó:
`The locked character, same style rules. ONE 1536x1024 image, 2 rows x 3 columns of 512x512 cells, feet on the same baseline.`

**Đứng thở, 4 khung lặp** (dùng 4 ô đầu, 2 ô cuối để trống)
```
Idle breathing loop in cells 1–4, cells 5–6 empty: chest and shoulders rise 1 art pixel in frames 2–3,
ponytail sways 1–2 art pixels, ruler end stays on the ground, feet never move.
```

**Chạy, 6 khung lặp**
```
Run cycle toward down-right: contact, down, passing, up, contact (other leg), passing.
Ruler held low behind and trailing. Ponytail bounces opposite to the body.
```

**Trúng đòn, 3 khung** (dùng 3 ô hàng trên)
```
Hit reaction in cells 1–3, bottom row empty: 1 flinch back with eyes shut, 2 body leaning back further,
3 return to ready stance.
```

## Hướng khác cho nhân vật

Thêm câu này vào cuối prompt của bước 2 hoặc 3:
`Same frames, but the character faces up-left (back 3/4 view).`

## Xử lý sau khi có ảnh

Lưu ảnh vào `art/tieu-viem/0/gpt/`, rồi chạy:
```
python3 tools/art/gpt_sheet.py art/tieu-viem/0/gpt/<tên>.png --block 6 --hold 3,2,3,1,5,3
```
Script làm các bước:
- Tách khung theo alpha, đọc cả sheet 2 hàng. Ảnh nền xanh vẫn xử lý được: xóa xanh và kéo kênh lục ở viền.
- Gộp mỗi khối 6×6 thành 1 pixel (ra sprite cao ~80 px, cỡ bạn đã duyệt); màu sáng và tối hơn trung bình khối được ưu tiên, nên viền và điểm sáng không mất.
- Ép về bảng màu chung, thêm viền 1 px, canh mốc mặt.
- Xuất sprite sheet và GIF. `--hold` là số nhịp 12 fps của từng khung.
