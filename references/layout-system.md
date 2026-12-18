# Hệ bố cục: đa dạng mà vẫn một nhà

Deck đẹp có hai lớp: **lớp lặp** (lưới, lề, chrome, font, màu) tạo cảm giác một nhà; **lớp đổi** (bố cục vùng nội dung) tạo nhịp để mắt không mỏi. Deck AI xấu thường hỏng cả hai: lặp sai thứ (cùng một bố cục) và đổi sai thứ (mỗi slide một kiểu card, một kiểu bo góc).

## Danh mục archetype

Gán mỗi layout trong `layouts.json` một archetype. Khi lập plan, chọn archetype theo hình dạng nội dung (bảng trong `content.md`), rồi chọn layout cụ thể của mẫu thuộc archetype đó.

| Nhóm | Archetype | Dùng cho | Mật độ |
|---|---|---|---|
| Khung | `cover` | Mở đầu: tên deck, phụ đề, người trình bày | thưa |
| | `agenda` | Mục lục 3–6 chương | vừa |
| | `section` | Chuyển chương: số chương + tên | rất thưa |
| | `closing` | Cảm ơn / CTA / liên hệ | thưa |
| Tuyên bố | `statement` | Một câu mạnh, chữ lớn | rất thưa |
| | `quote` | Trích dẫn + nguồn | thưa |
| | `big-number` | 1 số then chốt + diễn giải | thưa |
| Văn bản | `title-body` | Tiêu đề + đoạn ngắn / 3 bullet | vừa |
| | `split-text-image` | Chữ một bên, ảnh một bên (50/50, 40/60) | vừa |
| | `image-full` | Ảnh tràn + chữ đè có lớp phủ | thưa |
| Nhóm ý | `two-up` / `three-up` / `four-up` | Ý song song dạng cột/card | vừa |
| | `grid-bento` | 4–6 ô kích thước khác nhau, ô lớn = ý chính | dày |
| | `list-numbered` | Danh sách có thứ tự, số lớn bên trái | vừa |
| | `icon-list` | 3–6 ý có icon | vừa |
| Quan hệ | `comparison` | A vs B, trước/sau, có/không | vừa |
| | `process` | Bước tuần tự ngang/dọc | vừa |
| | `timeline` | Mốc thời gian | vừa |
| | `matrix-2x2` | Phân loại 2 trục | vừa |
| | `diagram` | Cây, vòng, phễu, kim tự tháp | vừa |
| Dữ liệu | `kpi-row` | 2–4 số cùng cấp | vừa |
| | `chart-focus` | 1 biểu đồ + 1 kết luận | vừa |
| | `chart-split` | Biểu đồ + 2–3 ý giải thích | dày |
| | `table` | Bảng ≤ 6 dòng × 5 cột | dày |
| Người & sản phẩm | `team` | Ảnh + tên + vai trò | vừa |
| | `gallery` | 3–6 ảnh có lưới | vừa |
| | `mockup` | Ảnh màn hình/sản phẩm lớn + chú thích | vừa |

## Quy tắc nhịp deck

1. **Không quá 2 slide liên tiếp cùng layout** (QA: `LAYOUT_REPEAT`). Ngoại lệ có chủ đích: chuỗi `process` từng bước cùng khung, ghi `"series": true` trong plan và báo trong QA.
2. **Một layout ≤ 30% số slide nội dung** (không tính cover/section/closing).
3. **Xen kẽ mật độ:** sau 2 slide dày cần 1 slide thưa (statement, big-number, quote, image-full).
4. **Xen kẽ hướng:** slide trước neo nặng bên trái → slide sau ưu tiên neo phải/giữa, hoặc dùng biến thể đảo chiều của layout (`variants`).
5. **Sáng/tối:** nếu mẫu có slide nền tối, dùng chúng cho `section`, `quote`, `statement`, `closing`, khoảng 1/4–1/3 deck, không đặt 2 slide tối liền nhau trừ khi mẫu làm vậy.
6. **Signature element** xuất hiện ở các điểm neo (cover, section, closing) và tối đa ~1/3 slide nội dung, để vẫn đặc biệt.
7. **Mỗi slide có một nhân vật chính:** một phần tử lớn nhất/đậm nhất (tiêu đề, số, ảnh, biểu đồ). Hai phần tử tranh nhau → thu một cái lại.

Kiểm nhanh khi xong plan: viết chuỗi archetype theo thứ tự, ví dụ
`cover · agenda · big-number · three-up · split · quote(dark) · section(dark) · process · chart-focus · comparison · statement · closing(dark)` → đọc lên phải thấy có nhịp, không có đoạn đơn điệu.

## deck-plan.json

```json
{
  "message": "…",
  "mode": "speaker",
  "slides": [
    {"n": 1, "layout": "cover-split", "archetype": "cover", "ref": "p01", "tone": "light",
     "zones": {"kicker": "Báo cáo năm 2026", "title": "Nông sản sạch cho mọi gia đình"},
     "notes": "Chào…"},
    {"n": 2, "layout": "stat-split", "archetype": "big-number", "ref": "p02", "tone": "light",
     "zones": {"stat": "68%", "caption": "Khách quay lại mua lần hai trong 30 ngày đầu", "card.title": "Vì sao họ quay lại?", "card.body": "Giao trong 2 giờ, đổi trả không cần lý do", "card.tag": "Dịch vụ"}}
  ],
  "rhythm_check": "cover · big-number · three-up · …",
  "derived_layouts": []
}
```

Mỗi giá trị trong `zones` đã được đếm theo `capacity`. Plan này là nguồn duy nhất khi dựng; sửa nội dung thì sửa plan trước.

## Khi mẫu thiếu layout: phái sinh đúng ngữ pháp

Mẫu Canva thường 5–15 trang, không đủ mọi dạng nội dung. Khi cần archetype mẫu không có:

1. Tìm layout mẫu **gần nhất về cấu trúc** (vd. cần `process` 4 bước, mẫu có `three-up` card).
2. Giữ nguyên: lưới, lề, vị trí khối tiêu đề, chrome, component (card, rule, pill), token.
3. Chỉ đổi: số cột/hàng và thêm yếu tố quan hệ **dựng từ element mẫu đã có** (vd. nối card bằng rule cùng độ dày `stroke.rule`, số bước dùng type `stat` thu nhỏ hoặc `kicker`).
4. Element mới hoàn toàn (vd. biểu đồ khi mẫu không có) → suy từ token: màu chuỗi lấy theo thứ tự `accent`, `bg-dark`, `muted`, `line`; nét/bo góc theo `stroke`/`radius`; chữ trục theo `chrome`; không lưới nền dày; nhấn 1 điểm bằng accent, còn lại trung tính.
5. Ghi vào `layouts.json` với `derived_from` + `why`, và nêu trong tóm tắt giao.

Không được: mượn layout/hiệu ứng từ phong cách khác (bento glassmorphism vào mẫu editorial phẳng), thêm card chỉ để "lấp chỗ trống".

## Khoảng trắng có chủ đích

- Khoảng trắng là một phần bố cục, không phải chỗ thiếu. Slide `statement` 80% trống là đúng.
- Nội dung ít mà layout nhiều vùng → đổi layout thưa hơn, không kéo giãn chữ hoặc thêm trang trí.
- Căn theo lưới mẫu: mọi khối bắt đầu trên một trong các mép trong `left_edges` / cột lưới; khoảng cách lấy từ `space.scale`.
- Nhóm theo gần–xa: các phần tử liên quan gần nhau (≤ `s-3`), các nhóm cách xa (≥ `s-8`); khoảng trên tiêu đề lớn hơn khoảng dưới.
