# Ghép order của người dùng vào hệ thiết kế

Order là yêu cầu riêng của người dùng: đổi font, đổi màu, giữ/bỏ element, nội dung mới. Sai lầm hay gặp: hiểu rộng hơn người dùng nói ("đổi màu" → đổi luôn cả bố cục), hoặc áp máy móc làm hỏng mẫu (màu mới làm chữ không đọc được). Bước này biến lời nói thành **bảng quyết định có phạm vi rõ**, rồi kiểm hậu quả trước khi dựng.

## 1. Phân loại order

Đọc yêu cầu và xếp mỗi ý vào đúng một loại:

| Loại | Ví dụ lời người dùng | Phạm vi mặc định |
|---|---|---|
| `content-only` | "giữ nguyên mẫu, chỉ thay nội dung của mình" | Không đổi token/component/layout nào |
| `recolor` | "đổi sang màu thương hiệu xanh #0057FF" | Chỉ `colors`; không đổi font, bố cục |
| `refont` | "dùng font Be Vietnam Pro" | Chỉ font của vai trò được nói, hoặc mọi vai trò nếu nói chung chung |
| `keep` / `drop` | "giữ mấy hình tròn trang trí", "bỏ khối ảnh" | Đúng element đó; layout phụ thuộc element bị bỏ phải có phương án thay |
| `add` | "thêm logo góc phải", "có slide timeline" | Dựng bằng token + ngữ pháp mẫu |
| `freedom` | "biến tấu thoải mái, miễn giữ tinh thần" | Cho phép phái sinh layout và biến thể component, vẫn giữ rule signature |

Câu mơ hồ → chọn cách hiểu **hẹp nhất** hợp lý, ghi vào `assumptions`, và nêu ở cổng 2.

## 2. Bảng ưu tiên khi xung đột

1. Ràng buộc đọc được: contrast WCAG (4.5:1 chữ thường, 3:1 chữ lớn ≥ 40px hoặc ≥ 30px đậm), cỡ chữ tối thiểu, chữ không tràn/chồng, font có dấu tiếng Việt.
2. Lời người dùng nói rõ ràng (order).
3. Rule **signature** của mẫu.
4. Các rule khác và token của mẫu.
5. Mặc định của skill.

Mức 1 thắng order: khi order phá khả năng đọc, **không im lặng sửa**; áp phương án gần nhất với ý người dùng và nói rõ ("Màu vàng #FFD400 làm chữ trắng trên nền vàng chỉ đạt 1.4:1, nên chữ trên nền vàng mình để màu ink #1E1B18").

## 3. Thay font giữ nhịp chữ

Thay font không chỉ là đổi tên. Font khác có độ cao chữ (x-height), độ rộng và độ đậm khác nhau, nên cùng size có thể to hơn/nhỏ hơn và tràn khung.

1. **Đúng vai trò:** đổi `fonts.<role>.family` cho vai trò được nói. "Đổi font" chung chung → đổi `body` + `display` nếu mẫu chỉ có 2 font; hỏi nếu mẫu có ≥ 3 font.
2. **Kiểm tiếng Việt:** font phải hiển thị đúng `ă â đ ê ô ơ ư` và dấu chồng (`ế ộ ữ ẫ`). Trên Google Fonts xem subset "Vietnamese". Không có → báo và đề xuất 2–3 font gần tinh thần có tiếng Việt (vd. thay Poppins → Be Vietnam Pro / Lexend; Playfair Display → Playfair Display có VN, Fraunces, Lora; Montserrat → Montserrat có VN, Plus Jakarta Sans).
3. **Bù kích thước:** so x-height / cap-height của font cũ và mới (render specimen hai font cạnh nhau). Điều chỉnh `size` theo tỉ lệ để **chiều cao chữ thường bằng nhau** (thường ±5–10%). Giữ line-height theo px tương đương; giữ tracking nếu font mới cùng loại (serif/sans), reset về 0 nếu đổi từ display sang text font.
4. **Bù weight:** weight cũ không có ở font mới → chọn weight gần nhất có độ đậm thị giác tương đương (so trong specimen).
5. **Font Canva không có bản web** (Canva Sans, font Pro độc quyền như Recoleta, TT Interphases): chọn font web gần nhất có tiếng Việt, xin người dùng duyệt specimen. Cặp đã dùng thật (18/12/2026, tiêu đề tiếng Việt đọc tốt):

   | Font mẫu | Thay bằng | Thông số đã chốt |
   |---|---|---|
   | Recoleta (serif mềm, tiêu đề) | Fraunces | `font-variation-settings: "SOFT" 100, "WONK" 0`, `opsz` 72, weight 600, tracking −0.045em, line-height 1.06 (đủ chỗ cho dấu chồng) |
   | TT Interphases (grotesk, chữ thân) | Inter | weight 400/700, tracking 0 |

   Nếu sẽ **giao vào Canva**: font thay phải có cả trên Google Fonts lẫn Canva (thử `search_fonts` và một dòng tiếng Việt trên Canva, xem `canva-delivery.md` bước 0). Fraunces và Inter đạt cả hai.
6. Sau khi đổi: chạy lại `specimen` và kiểm lại `capacity` của layout (font rộng hơn → giảm `maxChars` theo tỉ lệ độ rộng trung bình).

## 4. Thay màu theo vai trò

Người dùng thường đưa 1–3 màu. Mẫu có 5–8 vai trò màu. Ánh xạ theo vai trò, không theo vị trí trong bảng:

1. Xác định vai trò **mang nhận diện** của mẫu (thường `accent`, đôi khi `bg-dark`/khối màu lớn). Màu chính của người dùng thay vào vai trò đó.
2. Màu phụ của người dùng → vai trò màu lớn thứ hai (`bg-dark`, `accent-2`).
3. Các vai trò trung tính (`bg`, `surface`, `ink`, `muted`, `line`) **giữ nguyên**, trừ khi chúng ngả màu theo accent cũ (vd. nền kem ấm đi với cam) → điều chỉnh sắc độ trung tính về cùng nhiệt độ với màu mới (ấm/lạnh), giữ nguyên độ sáng.
4. Sắc độ phái sinh (hover, nền nhạt của accent, viền): tính lại từ màu mới bằng cùng công thức mẫu dùng (vd. mẫu dùng accent 12% trên nền → dùng `color-mix(in oklch, var(--color-accent) 12%, var(--color-bg))`).
5. **Kiểm contrast** mọi cặp chữ/nền trong `colors.*.on` và các type token. Không đạt → đổi màu chữ trên nền đó (ink ↔ bg), không đổi màu thương hiệu.
6. Giữ **tỉ lệ diện tích** của mẫu (60/30/10). Màu người dùng rất rực → cân nhắc dùng ở vai trò 10%, nói rõ.

## 5. Keep / drop / add element

- `drop` một component → mọi layout dùng nó cần phương án: thay bằng component cùng chức năng trong mẫu, hoặc bỏ vùng và cân lại khoảng trắng. Ghi trong `order.json`.
- `keep` → đưa vào danh sách "bắt buộc giữ" để QA review bằng mắt có kiểm.
- `add` (logo, slide dạng mới) → dựng bằng token + ngữ pháp: cùng bo góc, cùng nét, cùng hệ màu, cùng vị trí neo với các element tương tự. Logo: góc mẫu dùng cho chrome, cỡ cao ~ 2× cỡ chữ chrome, trên mọi slide trừ cover/closing nếu mẫu làm thế.

## 6. order.json

```json
{
  "type": ["recolor", "refont"],
  "keep": ["layouts", "components", "decor", "chrome"],
  "drop": [],
  "add": [{"what": "logo", "where": "chrome góc phải trên", "file": "sources/logo.svg"}],
  "fonts": {"display": {"from": "Fraunces", "to": "Playfair Display", "sizeScale": 1.04}},
  "colors": {"accent": {"from": "#D9481F", "to": "#0057FF"}, "bg": {"from": "#F3EEE6", "to": "#F2F3F7", "why": "đổi nhiệt độ nền theo xanh lạnh"}},
  "content": {"source": "sources/noi-dung.docx", "language": "vi", "mode": "speaker", "slides": 12},
  "must_include": ["slide số liệu doanh thu Q3", "lời cảm ơn đối tác"],
  "must_avoid": ["ảnh stock người cười"],
  "assumptions": ["Không nói về font body → giữ Be Vietnam Pro"],
  "conflicts": [{"issue": "chữ trắng trên accent mới 3.1:1", "resolution": "chữ ink trên accent", "status": "đã báo"}]
}
```

Sau khi viết: tạo `tokens.order.json` (= tokens + thay đổi), chạy `deckkit specimen` ra thư mục `style-spec/order/`, và trình cổng 2 bằng tóm tắt:

> **Mình sẽ:** dựng 12 slide theo mẫu chính, thay nội dung của bạn.
> **Đổi:** accent cam → xanh #0057FF; font tiêu đề Fraunces → Playfair Display (tăng 4% cho cân chiều cao chữ).
> **Giữ nguyên:** bố cục, card, khối màu tràn mép, footer.
> **Lưu ý:** chữ trên khối xanh để màu đen vì chữ trắng chỉ đạt 3.1:1.
