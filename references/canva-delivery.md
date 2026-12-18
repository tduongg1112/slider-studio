# Giao deck vào Canva

Đọc file này khi người dùng muốn kết quả nằm trong Canva của họ ("xuất vào Canva", "đưa lên Canva để mình sửa tiếp"). Mục tiêu: mở Canva thấy deck **giống bản HTML đã qua QA**, chữ và ghi chú thuyết trình sửa được.

Mọi số đo và hành vi dưới đây đo trên Canva MCP ngày 18/12/2026 (deck 11 slide, Fraunces + Inter, tiếng Việt). Canva có thể đổi, nên vẫn kiểm thumbnail sau mỗi lần áp.

## Chọn đường

| Đường | Dùng khi | Được | Đổi lại |
|---|---|---|---|
| **A. Lai: ảnh nền + chữ Canva** (mặc định) | Deck dựng mới; order có đổi font, màu hoặc bố cục | Giống bản HTML gần như tuyệt đối; mọi chữ là khung chữ Canva sửa được; có speaker notes | Hình trang trí, card, biểu đồ SVG nằm trong ảnh nền: dời card hay đổi màu khối thì phải dựng lại ảnh nền |
| **B. Sửa tại chỗ trên bản sao mẫu** | Order `content-only` (đổi màu vài chỗ cũng được), giữ font của mẫu, số slide gần số trang mẫu | Mọi element gốc của mẫu vẫn sửa được | `format_text` không đổi được font family, nên order `refont` không đi đường này; bố cục mới phải tự dựng bằng `add_shape` |

Không dùng hai cách sau (đã thử, không ra design):
- Đẩy `deck.pdf` qua `create-upload-url`: PDF trả về `fileId`, **không** thành design. Chỉ ảnh mới trả `mediaId` dùng được.
- `import-design-from-url`: cần URL công khai. Không tải file của người dùng lên dịch vụ lưu trữ bên thứ ba để lấy URL, và không gợi ý người dùng làm thế.

Vì sao không dựng lại trang trí bằng `add_shape`: Canva chỉ có hình cơ bản; gradient mờ, glow, mask, biểu đồ SVG đều mất. Mỗi hình thêm một nguồn `layout_warnings`. Ảnh nền giữ đúng thiết kế, trong khi thứ người dùng hay sửa nhất là chữ. Người dùng cần dời được một khối cụ thể thì tạm ẩn khối đó trong HTML khi chạy `canva-layers` (ảnh nền không có nó), rồi dựng lại bằng `add_shape`.

## Đường A, từng bước

Điều kiện: `deckkit qa` đã về 0 lỗi; bản HTML là bản chốt. Sửa nội dung sau khi đã lên Canva tốn gấp nhiều lần sửa trong HTML.

**0. Thử font tiếng Việt trên Canva (một lần mỗi font mới).** Mở transaction trên design làm việc, `add_text` một dòng có `ă â đ ê ô ơ ư ế ộ ữ ẫ Ỗ` cho mỗi font (`font_ref: search_fonts("<tên>")?.fontRef`), xem thumbnail, rồi `finalize: "cancel"`. Đã đạt ngày 18/12/2026: Fraunces, Inter, Recoleta, TT Interphases. Lúc ghép order (bước 4 của `SKILL.md`), nên chọn font **có cả trên Google Fonts lẫn Canva**, để bản HTML và bản Canva giống nhau.

**1. Tách lớp.**
```bash
python3 <skill>/scripts/deckkit.py canva-layers build/deck.html --out canva
```
Ra `canva/bg/bg-NN.png` (slide đã ẩn chữ bằng `-webkit-text-fill-color: transparent`, nên icon/SVG dùng `currentColor` vẫn giữ màu) và `canva/layers.json` (mỗi khối chữ: toạ độ, các run màu/font/đậm, căn lề, chỗ xuống dòng thật của trình duyệt, notes). Mở 2–3 ảnh nền kiểm: không sót chữ HTML. Những chữ sau **cố ý** ở lại trong ảnh nền, không thành khung chữ Canva: chữ trong `<svg>` (nhãn biểu đồ), chữ gradient (`background-clip: text`), chữ xoay/nghiêng (tự nhận), và mọi thứ gắn `data-canva-skip` (vd. số trang trí khổng lồ có hiệu ứng). Lệnh in số đoạn giữ trong ảnh mỗi trang. Người dùng cần sửa nhãn biểu đồ thì viết nhãn bằng HTML thay vì SVG text.

**2. Tải ảnh nền lên.** Mỗi ảnh một URL: gọi công cụ MCP `create-upload-url` (gọi nhiều cái trong cùng một lượt được), rồi:
```bash
python3 <skill>/scripts/deckkit.py canva-upload canva/bg/bg-01.png --url '<uploadUrl>' --media canva/media.json
```
Lệnh POST byte ảnh (`Content-Type: application/octet-stream`), nhận `{"mediaId": "MA…"}` và ghi vào `media.json` theo số trang. URL chỉ dùng **một lần** và hết hạn sau khoảng 30 phút: HTTP 400 nghĩa là URL đã dùng/hết hạn, lấy URL mới.

**3. Tạo design làm việc.** `copy-design(design_id=<bản mẫu của người dùng>, page_numbers: [1])` → design mới cùng khổ, nằm **cùng tài khoản và team** với bản mẫu. Ghi lại `id` và `edit_url`.

**4. Sinh mã từng trang.**
```bash
python3 <skill>/scripts/deckkit.py canva-code canva --media canva/media.json \
  --font "Fraunces=Fraunces@1.25" --font "Inter=Inter" \
  --title "<tên deck>" --clear-first-page --add-pages
```
`--font` ánh xạ family CSS → tên tìm trong Canva (hoặc `fontRef` dạng `YAFdJpU7Kkk,0`), `@k` là hệ số nới độ rộng (mặc định: Fraunces 1.25, Inter 1.08, font khác 1.15). Ra `canva/code/sNN.js` (thân hàm cho `edit-design-v2`) và `canva/plan.md`. **Đọc `plan.md`**: nó báo trang nào thiếu `media_id`, thiếu notes, và cặp khối nào có thể chồng nhau trên Canva.

**5. Mở transaction.** `read-design(design_id, open_transaction: true, filter: {fields: ["page_metadata"]})` → `transaction_id`, kèm `code_guide` và `function_reference`. Đọc hai tài liệu này một lần mỗi phiên vì Canva có thể đổi hàm.

**6. Áp từng trang**, mỗi trang một lần gọi:
- Trang 1: `edit-design-v2(transaction_id, page_index: 1, code: <nội dung s01.js>)`. Mã trang 1 xoá element của trang mẫu đã copy, đổi tên design, đặt ảnh nền, thêm chữ và notes, rồi thêm N−1 trang trống.
- Trang k: `page_index: k`, `code: <sk.js>`.
- Sau **mỗi** lần áp: xem thumbnail và `layout_warnings`. Sửa ngay trên trang đó bằng `move` / `resize` / `replace_text` với `locator_id` mà cảnh báo nêu (id của chữ vừa thêm chỉ có sau lần gọi đó, nên sửa là một lần gọi tiếp theo, cùng `page_index`). Tối đa 2 vòng sửa mỗi trang; còn lỗi thì dừng và báo người dùng.

**7. Commit.** Hết cảnh báo ở mọi trang → `edit-design-v2(transaction_id, finalize: "commit")` (không kèm `code`). Canva từ chối commit khi còn cảnh báo. Người dùng đã yêu cầu "xuất vào Canva" là đồng ý commit; chưa rõ thì gửi thumbnail và hỏi trước.

**8. Kiểm và báo.** `read-design(design_id, filter: {fields: ["page_metadata"]})`: số trang đúng N. Báo người dùng: tên design, `edit_url`, số trang, và chỗ nào là ảnh (không sửa được). Nhắc: design nằm **cùng team với bản mẫu**. Người dùng có nhiều team mà không thấy thì: ảnh đại diện → Switch teams → Projects → tìm theo tên design.

## Bẫy đã gặp

| Hiện tượng | Nguyên nhân | Cách xử lý (đã có trong script, trừ chỗ ghi khác) |
|---|---|---|
| Chữ xuống dòng khác HTML, mồ côi một từ | Canva bỏ qua `&nbsp;` | `canva-layers` chèn `\n` đúng chỗ trình duyệt ngắt dòng và đổi NBSP thành dấu cách |
| Tiêu đề serif một dòng bị gãy thành hai | Fraunces trên Canva rộng hơn Chrome | Nới ×1.25. Còn `text_overflow` → `resize` rộng thêm ~15% (căn giữa thì dời `left` lùi một nửa phần thêm) |
| Nhãn dưới số lớn bị báo `overlap` | Hộp chữ Canva cao (n−1)·line_height·cỡ + ~1,19·cỡ; dòng cuối của số lớn thò xuống nhãn | `plan.md` báo trước số px; `move` khối dưới xuống chừng đó |
| Chú thích có ô màu bị gộp thành một khối nhiều dấu cách | Các mục inline trong cùng khối cha | Tự tách khi khoảng hở ngang > 0,8 em. Thấy khối còn chuỗi dấu cách dài thì xem lại HTML |
| Số căn giữa bị lệch | Khối co theo chữ, căn giữa bằng flex của khung cha | Tự nhận và đặt `text_align: center`, nới đều hai bên |
| Font về mặc định | `search_fonts` trả "kết quả gần nhất", có thể là font khác | Mã chỉ dùng `fontRef` khi tên khớp; không khớp thì truyền thẳng ref: `--font "Fraunces=YAFdJpU7Kkk,0"` |
| Trang thêm bằng `add_page` hiện `design_type: custom` | Hành vi Canva | Vô hại |
| Trang mẫu có sẵn cảnh báo chồng (ảnh glow đè mọi thứ) | Thiết kế gốc | `--clear-first-page` xoá sạch, trang trí nằm trong ảnh nền nên không còn cảnh báo |

Đơn vị: `letter_spacing` tính bằng em (px / cỡ chữ, vd. −0.045), `line_height` là hệ số nhân. Ref font đã gặp (có thể đổi, ưu tiên `search_fonts`): Fraunces `YAFdJpU7Kkk,0`, Inter `YAFdJvSyp_k,3`, Recoleta `YAFcf2ThYuU,2`, TT Interphases `YAEnS2G4JLg,0`. Độ đậm Canva mới thử 4 giá trị: `normal`, `medium`, `semibold`, `bold`.

`--clear-first-page` xoá theo `describe_page().elements`; cách này chưa chạy thật lần nào. Thumbnail trang 1 còn sót element mẫu thì lấy `locator_id` từ `read-design` (trường `design_content`) và `remove({ locator_id })` từng cái.

## Đường B, tóm tắt

1. `copy-design` cả bản mẫu (hoặc các trang cần dùng). Người dùng tự nhân bản trang trong Canva cũng được.
2. `read-design(open_transaction: true, filter: {fields: ["page_metadata", "design_content"]})` → `locator_id` từng khung chữ.
3. Thay chữ **tại chỗ**: `replace_text({ locator_id, text, max_lines })`. Không `remove` rồi `add_text` ở toạ độ cũ, vì đó là nguyên nhân số một làm vỡ bố cục theo hướng dẫn của chính Canva. Đổi màu: `format_text({ color })`, `recolor` cho hình. Thêm trang: `duplicate_page`. Thừa: `remove`.
4. Ảnh mới: tải lên như bước 2 ở trên, rồi `add_image({ media_id, … })`.
5. Xem thumbnail + cảnh báo sau mỗi trang, rồi commit như đường A.
