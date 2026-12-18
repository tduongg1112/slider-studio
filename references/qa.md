# QA & chau chuốt

Hai lớp, làm đủ cả hai: **máy đo** (bắt lỗi khách quan, lặp lại được) và **mắt nhìn** (bắt lỗi thẩm mỹ, sự khớp với mẫu). Máy đo sạch chưa chứng minh deck đẹp.

## Lớp 1: QA tự động

```bash
python3 <skill>/scripts/deckkit.py qa build/deck.html --tokens style-spec/tokens.order.json --out qa --refs ingest/pages
```

Đầu ra: `qa/report.md` (đọc cái này), `qa/report.json`, `qa/slides/sNN.png`, `qa/deck-sheet.png`, `qa/compare.png` (trang mẫu `data-ref` đặt cạnh slide dựng). Mã thoát 1 khi còn lỗi.

| Mã | Mức | Nghĩa | Sửa đúng cách |
|---|---|---|---|
| `TEXT_OVERFLOW_BOX` | lỗi | Chữ tràn khỏi khung chứa (card, panel, vùng `data-box`) | Viết gọn / tách slide / layout sức chứa lớn hơn. Không thu chữ, không nới khung lệch lưới |
| `CLIPPED` | lỗi | Chữ bị `overflow:hidden` cắt | Như trên |
| `OUT_OF_SLIDE` | lỗi | Chữ vượt khỏi slide | Như trên |
| `TEXT_OVERLAP` | lỗi | Hai khối chữ đè nhau | Sửa toạ độ vùng; cố ý chồng (chữ đè số mờ) → `data-allow-overlap` |
| `FONT_OFF_TOKEN` | lỗi | Font ngoài token (thường do fallback hoặc gõ sai tên) | Dùng class `t-*`; kiểm tên family |
| `FONT_NOT_LOADED` | lỗi | Font không tải, đang hiện font dự phòng | Sửa URL css2 / `@font-face`; kiểm mạng |
| `FONT_TOO_SMALL` | lỗi | Cỡ chữ < `qa.minFontPx` | Dùng type token; chrome thật thì gắn `data-chrome` |
| `COLOR_OFF_TOKEN` | lỗi | Màu chữ/nền/viền không có trong token | Dùng biến `--color-*`; màu phái sinh hợp lệ → thêm `qa.allowColors` kèm lý do |
| `LOW_CONTRAST` | lỗi | Dưới 4.5:1 (chữ thường) / 3:1 (chữ lớn), đo với màu nền khối gần nhất dưới chữ | Đổi màu chữ theo `colors.*.on`; không đổi màu thương hiệu. Máy đo sai nền (vd. chữ nằm trên hình CSS mà không phải nền của khối cha) → kiểm bằng mắt rồi `data-contrast-ok` |
| `LAYOUT_REPEAT` | lỗi | > 2 slide liền cùng layout | Đổi layout/biến thể theo `layout-system.md`; chuỗi có chủ đích → nêu lý do |
| `IMG_BROKEN` | lỗi | Ảnh không tải | Sửa đường dẫn |
| `OUTSIDE_SAFE_AREA` | cảnh báo | Chữ ngoài vùng an toàn | Kéo vào lưới; cố ý → `data-bleed` |
| `LAYOUT_OVERUSED` | cảnh báo | Một layout > 30% slide nội dung | Thay bớt bằng layout cùng archetype hoặc archetype khác phù hợp |
| `TOO_DENSE` | cảnh báo | Quá số từ/slide. Với `<html lang="vi">` ngưỡng nhân 1,6 vì tiếng Việt đếm theo âm tiết (đổi qua `qa.wordFactor`) | Cắt chữ, chuyển sang notes, tách slide |
| `TOO_MANY_SIZES` | cảnh báo | > 5 cỡ chữ trên một slide | Gộp về type token |
| `SEPARATOR_JOIN` | cảnh báo | Nhiều ý ghép bằng `·` `•` `|` trên một dòng | Tách dòng / dùng component; mẫu thật sự dùng kiểu này → `data-qa-allow-sep` |
| `WIDOW` | cảnh báo | Dòng cuối chỉ một từ ngắn | Viết lại hoặc `&nbsp;` |
| `IMG_UPSCALED` | cảnh báo | Ảnh bị phóng to, sẽ mờ | Ảnh độ phân giải cao hơn |
| `NO_LAYOUT_ATTR` | cảnh báo | Thiếu `data-layout` | Thêm vào mọi slide |
| `CONTRAST_MANUAL` | thông tin | Chữ trên ảnh, gradient, SVG hay canvas: máy không đo được | Kiểm bằng mắt rồi `data-contrast-ok` |
| `CONTRAST_ACCEPTED` | thông tin | `LOW_CONTRAST` trên phần tử đã gắn `data-contrast-ok` | Chỉ cần nêu trong thẻ điểm nếu tỉ lệ thật sự thấp |
| `GLOW_SHADOW` | thông tin | Bóng không lệch (glow) | Chỉ giữ nếu mẫu có |

Mục tiêu: **0 lỗi**. Cảnh báo còn lại phải có lý do ghi trong tóm tắt giao.

## Lớp 2: Review bằng mắt

Mở `qa/compare.png` rồi từng `qa/slides/sNN.png` ở kích thước thật. Với **mỗi slide** trả lời bằng chứng cụ thể (không trả lời "ổn"):

**A. Khớp mẫu**
1. Đặt cạnh trang mẫu: lề, vị trí tiêu đề, cỡ chữ, khoảng cách có trùng không? Lệch > 8px ở cùng vai trò là lỗi.
2. Component có đúng giải phẫu (bo góc, viền, padding, bóng) không?
3. Signature element và "nhận diện bắt buộc" trong `rules.md` có mặt đúng chỗ không?
4. Có element nào **không có trong inventory** và không có ghi chú phái sinh? → xoá hoặc ghi lý do.

**B. Phân cấp & bố cục**
5. Nheo mắt (squint test): còn nhận ra phần tử chính, phụ, nhóm theo đúng thứ tự không?
6. Một nhân vật chính duy nhất?
7. Khoảng cách: nhóm liên quan gần, nhóm khác xa; trên tiêu đề rộng hơn dưới?
8. Căn lề: mọi mép trái nằm trên đường lưới? Các khối song song bằng nhau, thẳng hàng?
9. Cân thị giác: slide có bị "đổ" về một góc mà mẫu không làm thế?

**C. Chữ**
10. Ngắt dòng tiếng Việt tự nhiên, không mồ côi, không tách cụm từ.
11. Dấu tiếng Việt hiển thị đúng, không bị cắt đỉnh/đáy (line-height đủ cho dấu chồng: `ấ`, `Ỗ`).
12. Ý song song cùng cấu trúc, cùng độ dài.
13. Tiêu đề nói ý, không phải nhãn.

**D. Cả deck** (xem `qa/deck-sheet.png`)
14. Đọc chuỗi layout: có nhịp (dày/thưa, sáng/tối, trái/phải) không? Có đoạn 3 slide trông giống nhau?
15. Chrome nhất quán (số trang đúng thứ tự, footer cùng vị trí).
16. Màu accent không bị lạm dụng (≤ 1 điểm nhấn/slide trừ khi mẫu khác).

## Danh sách AI slop phải loại

Bất kỳ thứ nào dưới đây xuất hiện mà **mẫu không có** → xoá:
- Card lưới đều nhau icon + tiêu đề + mô tả làm cấu trúc mặc định cho mọi slide; card lồng card.
- Kicker/eyebrow trên mọi tiêu đề; số chương "01 / 02 / 03" trang trí khi thứ tự không mang ý nghĩa.
- Gradient tím–xanh, chữ gradient, glassmorphism, glow, bóng cứng lệch (neo-brutalism) khi mẫu phẳng.
- Viền màu một bên của card (thanh dọc bên trái).
- Emoji hay ký tự Unicode làm icon; icon trộn nhiều bộ.
- Badge/tag/pill gắn vào mọi thứ; nhãn "NEW", "HOT", "PRO" tự bịa.
- Ghép "A · B · C" hay "A | B" để nhồi nhiều ý một dòng.
- Hero-metric rập khuôn: số to + nhãn nhỏ + 3 số phụ + accent, lặp lại nhiều slide.
- Câu sáo rỗng ("Trong thời đại số ngày nay…", "Không chỉ là X, mà còn là Y"), câu hỏi tu từ dồn dập.
- Số liệu, trích dẫn, logo khách hàng tự bịa.
- Ảnh stock chung chung chỉ để lấp chỗ trống; minh hoạ phong cách khác mẫu.
- Sọc chéo, lưới nền, noise/grain khi mẫu không dùng chất liệu đó.

## Checklist chau chuốt cuối (trước khi giao)

- [ ] QA tự động: 0 lỗi; cảnh báo còn lại có lý do.
- [ ] Đã xem từng slide ở kích thước thật, không chỉ ảnh thu nhỏ.
- [ ] Căn quang học: chữ to (≥ 120px) có thể cần dịch trái 2–6px để mép chữ thẳng với mép chữ nhỏ; dấu ngoặc kép treo ra ngoài lề ở quote.
- [ ] Số liệu: cùng định dạng, cùng đơn vị, `tabular-nums` khi xếp cột.
- [ ] Số trang, tên chương, ngày tháng đúng.
- [ ] Ghi chú thuyết trình có cho các slide cần giải thích.
- [ ] Không còn chữ mẫu (lorem, nội dung của template gốc) sót lại.
- [ ] Chỗ thiếu dữ liệu còn `[cần …]` đã liệt kê cho người dùng.
- [ ] Xuất PDF và mở xem trang 1, giữa, cuối: font, màu, ảnh giống bản HTML.

## Vòng sửa

Tối đa 3 vòng (QA → sửa → QA). Mỗi vòng sửa ở **mức hệ** trước (token, component, layout), mức slide sau. Sau 3 vòng còn lỗi: dừng, báo người dùng lỗi nào, ở slide nào, phương án (cắt nội dung / thêm slide / chấp nhận ngoại lệ).

## Thẻ điểm gửi kèm khi giao

```
Deck: 12 slide · 8 layout (2 phái sinh: process-4, chart-focus) · chế độ nói
QA: 0 lỗi · 2 cảnh báo (WIDOW s07 giữ vì là tên riêng; OUTSIDE_SAFE_AREA s01 là ảnh tràn mép có chủ đích)
Khớp mẫu: lề/thang chữ/component trùng mẫu; signature (khối xanh tràn mép) ở cover, section, closing
Order đã áp: accent → #0057FF; font tiêu đề → Playfair Display (+4%)
Cần bạn bổ sung: [cần số liệu] doanh thu Q3 ở s05
```
