---
name: slider-studio
description: Dựng slide thuyết trình đẹp, chỉn chu từ một hay nhiều mẫu Canva (link, template, file PDF/PPTX/PNG xuất từ Canva). Extract đầy đủ style, font, màu, element, component, bố cục và rule thiết kế, ghép order của người dùng (font, màu, nội dung mới) rồi dựng deck đa dạng layout, có QA tự động; giao bằng HTML/PDF hoặc đưa thẳng vào Canva của người dùng với chữ sửa được. Dùng khi người dùng đưa link/mẫu Canva hoặc slide tham khảo và muốn làm slide "theo đúng style này", "extract style mẫu", "làm deck giống template", "thay nội dung/màu/font vào mẫu", "xuất vào Canva của tôi".
---

# Slider Studio

Biến mẫu Canva người dùng yêu thích thành **một hệ thiết kế đo được** (tokens + components + layouts + rules), rồi dựng deck mới bằng chính hệ đó: đúng style, đa dạng bố cục, gọn nội dung, không AI slop.

Skill này chạy được trên mọi agent đọc được file và chạy Python (Claude, GPT/Codex, Antigravity, Cursor…). Chỗ nào cần công cụ riêng (Canva MCP, trình duyệt, đọc ảnh) đều có đường dự phòng.

## Vì sao deck AI thường xấu, và skill này chặn từng lỗi ra sao

| Lỗi quen thuộc | Cách skill chặn |
|---|---|
| Nhồi chữ, slide nào cũng 6–8 bullet | Mỗi layout có **sức chứa** (số ký tự / dòng / item) đo từ mẫu; vượt thì **tách slide**, không thu nhỏ chữ (bước 5) |
| Từ đầu đến cuối một kiểu bố cục | Deck plan bắt buộc **nhịp bố cục**: không quá 2 slide liền nhau cùng layout, mỗi layout ≤ 30% slide nội dung; QA đếm tự động (bước 6, 8) |
| Thẻ, tag, icon, emoji trang trí vô nghĩa | Chỉ dùng element **có trong inventory** của mẫu; element mới phải suy ra từ "ngữ pháp" mẫu và ghi lý do (bước 3, 7) |
| Element lệch style mẫu (bo góc, nét, bóng, màu khác) | Mọi giá trị đi qua token; QA báo màu / font ngoài token là **lỗi** (bước 8) |
| Hiểu sai order của khách | Order được chuẩn hoá thành `order.json` với bảng ưu tiên rõ ràng và **xác nhận lại** trước khi dựng (bước 4) |
| Font không có dấu tiếng Việt, chữ tràn, chồng, contrast kém | QA đo bằng trình duyệt thật: tràn khung, chồng chữ, ngoài vùng an toàn, cỡ chữ tối thiểu, contrast WCAG, font không tải (bước 8) |

## Nguyên tắc bất biến

1. **Đo trước, đoán sau.** Mọi số (font, size, màu, khoảng cách, bo góc) phải có nguồn: file PPTX/PDF đo được > Canva MCP > đo trên ảnh > suy đoán. Spec ghi rõ nguồn của từng giá trị; giá trị đoán đánh dấu `"source": "estimated"`.
2. **Order của người dùng thắng mẫu**, nhưng chỉ ở đúng phạm vi họ nói. Họ đổi font tiêu đề thì không tự đổi font body. Họ nói "giữ nguyên mẫu" thì không "cải tiến".
3. **Không bịa.** Không tự thêm số liệu, trích dẫn, logo, badge, mô tả mà nội dung gốc không có. Thiếu dữ liệu → để chỗ trống có nhãn `[cần số liệu]` và báo người dùng.
4. **Một slide, một ý.** Tiêu đề nói được "ý chính" của slide; phần thân chứng minh tiêu đề.
5. **Lặp để nhận diện, đổi để giữ nhịp.** Chrome (logo, số trang, footer, lưới) lặp đều; bố cục phần nội dung phải đổi theo hình dạng nội dung.
6. **Hoàn thiện mới giao.** QA về 0 lỗi, đã xem ảnh từng slide cạnh trang mẫu tương ứng.

## Workflow (9 bước, 3 cổng xác nhận)

Làm việc trong một thư mục dự án, ví dụ `deck-work/<tên>/`:

```
deck-work/<tên>/
  sources/        file gốc: PDF, PPTX, PNG xuất từ Canva
  ingest/         kết quả deckkit ingest: pages/pNN.png, raw/*.json, summary.md, contact-sheet.png, assets/
  style-spec/     tokens.json, components.md, layouts.json, rules.md, theme.css, coverage.md, specimen.png
  order.json      yêu cầu người dùng đã chuẩn hoá
  content/        outline.md (nội dung đã lọc, chia slide)
  deck-plan.json  slide → layout → nội dung theo vùng
  build/          deck.html (+ assets/)
  qa/             report.md, slides/sNN.png, deck-sheet.png, compare.png
  export/         deck.pdf, png/, deck-image.pptx
```

Script: `scripts/deckkit.py` (cần `python-pptx pymupdf pillow numpy playwright`; trình duyệt Chrome/Chromium). Gọi bằng đường dẫn tuyệt đối tới thư mục skill.

### Bước 1. Nhận yêu cầu (hỏi một lần, gom tất cả)

Hỏi gộp trong **một** tin, chỉ hỏi những gì chưa có:
- Nguồn mẫu: link Canva / template, hay file đã tải. Nhiều mẫu thì mẫu nào là **chính** (quyết định style), mẫu nào chỉ lấy một phần (vd. "lấy layout biểu đồ của mẫu B"). Link thư viện template (`canva.com/templates/…`) thì nhờ luôn trong tin này: bấm **Use this template** rồi gửi link bản design vừa tạo. Không tự tải trang template bằng script: Canva chặn (403) và giả trình duyệt để lách bị coi là truy cập trái phép.
- Nội dung: văn bản, tài liệu, số liệu, ảnh, logo.
- Mục đích & khán giả; **chế độ**: thuyết trình trực tiếp (ít chữ) hay gửi đọc (nhiều chữ hơn).
- Số slide mong muốn (hoặc thời lượng nói).
- Thay đổi so với mẫu: font, màu, giữ / bỏ element nào, chỉ thay nội dung hay được phép biến tấu.
- Định dạng giao: HTML trình chiếu (mặc định) + PDF; PPTX ảnh; hoặc đưa vào Canva (ảnh nền + chữ Canva sửa được + notes, xem `canva-delivery.md`).

Người dùng đã nói rõ phần nào thì không hỏi lại. Thiếu thông tin không chặn việc → tự chọn mặc định hợp lý và ghi vào `order.json` mục `assumptions`.

### Bước 2. Lấy nguồn mẫu → đọc `references/acquire.md`

Thứ tự ưu tiên: **PDF + PPTX xuất từ Canva** (`export-design` qua MCP hoặc người dùng tự tải) > Canva MCP `read-design` (chữ, khung chữ, notes, thumbnail) > ảnh PNG từng trang > chụp link `/view` của một design bằng công cụ trình duyệt thật. Rồi chạy:

```bash
python3 <skill>/scripts/deckkit.py ingest sources/ --out ingest
```

Đọc `ingest/summary.md` trước, sau đó **xem từng ảnh trang** `ingest/pages/pNN.png` (không chỉ contact sheet).

### Bước 3. Extract hệ thiết kế → đọc `references/extraction.md` và `references/spec-format.md`

Làm theo đúng giao thức 4 lượt: (A) kiểm kê từng trang, (B) gom thành token, (C) gom thành component, (D) gom thành layout và rule. Kết quả là `style-spec/` gồm `tokens.json`, `components.md`, `layouts.json`, `rules.md`, `theme.css`, `coverage.md`.

**Cổng chất lượng extract** (tự kiểm, không qua thì làm lại lượt tương ứng):
- `coverage.md`: **mọi** phần tử nhìn thấy trên **mọi** trang đã được gán vào token / component / layout, hoặc ghi rõ là one-off. Không còn ô trống.
- Trả lời được không cần mở lại ảnh: nền slide sáng và tối dùng màu nào; tiêu đề cỡ bao nhiêu, font gì, tracking bao nhiêu; lề trái/phải; khoảng cách tiêu đề → nội dung; bo góc card; có bóng không; có bao nhiêu layout khác nhau và mỗi cái chứa tối đa bao nhiêu chữ.
- Không có giá trị nào trong `theme.css` nằm ngoài `tokens.json`.

Dựng bảng style để người dùng duyệt:

```bash
python3 <skill>/scripts/deckkit.py specimen style-spec/tokens.json --out style-spec
python3 <skill>/scripts/deckkit.py sheet ingest/pages/*.png --out style-spec/layouts-sheet.png --title "Layouts"
```

**CỔNG 1 (người dùng):** gửi `specimen.png` + bảng layout (id, tên, trang mẫu, dùng cho nội dung gì) + danh sách component + 3–6 rule quan trọng nhất. Hỏi: "Mình đã bắt đúng style chưa? Có element nào thiếu không?". Người dùng đã nói "cứ làm luôn" thì gửi kèm kết quả cuối, không dừng chờ.

### Bước 4. Chuẩn hoá order → đọc `references/order-merge.md`

Viết `order.json`: phạm vi giữ / đổi, bảng thay font (theo vai trò), bảng thay màu (theo vai trò, kèm sắc độ phái sinh), nội dung, chế độ, số slide, giả định. Áp thay đổi vào **bản sao** token (`tokens.json` → `tokens.order.json`), chạy lại `specimen`. Kiểm contrast và dấu tiếng Việt của font mới.

**CỔNG 2 (người dùng, gộp được với cổng 1):** tóm tắt order thành 3–6 dòng "Mình sẽ: … / Giữ nguyên: … / Đổi: …" + specimen sau khi đổi. Mọi chỗ order mâu thuẫn với mẫu (vd. màu mới làm chữ trắng không đọc được) phải nêu ra kèm phương án.

### Bước 5. Lọc nội dung → đọc `references/content.md`

Từ nội dung thô: tìm thông điệp chính, dựng mạch (mở → vấn đề → giải pháp/bằng chứng → kết), viết tiêu đề nói ý, cắt chữ theo sức chứa layout, chọn hình thức thể hiện theo **hình dạng dữ liệu** (số lớn, so sánh, quy trình, trích dẫn…). Ghi `content/outline.md`. Nội dung vượt sức chứa thì tách slide; phần chi tiết bị cắt đưa vào ghi chú thuyết trình.

### Bước 6. Lập deck plan → đọc `references/layout-system.md`

Gán mỗi slide một layout từ `layouts.json` theo hình dạng nội dung, rồi kiểm nhịp: mở/kết, slide chuyển chương, xen kẽ dày/thưa, sáng/tối (nếu mẫu có), không quá 2 slide liền cùng layout. Thiếu layout cho một dạng nội dung → **phái sinh** layout mới từ lưới + component của mẫu (ghi `derived_from` và lý do), không mượn style ngoài.

**CỔNG 3 (người dùng, tuỳ chọn với deck ≥ 10 slide):** bảng `# | tiêu đề | layout | trang mẫu` để duyệt nhanh trước khi dựng.

### Bước 7. Dựng deck → đọc `references/build.md`

Bắt đầu từ `assets/deck-template.html` (stage cố định 1920×1080, điều hướng, chế độ QA/in). Dán `theme.css` (tokens + components + layouts). Mỗi slide: `<section class="slide L-<layout>" data-layout="<layout>" data-ref="pNN">`. Dựng từng đợt 3–5 slide; sau mỗi đợt chụp và xem.

### Bước 8. QA & chau chuốt → đọc `references/qa.md`

```bash
python3 <skill>/scripts/deckkit.py qa build/deck.html --tokens style-spec/tokens.order.json --out qa --refs ingest/pages
```

Sửa đến khi **0 lỗi** (cảnh báo phải có lý do giữ lại). Sau đó review bằng mắt theo rubric trong `qa.md`: xem `qa/compare.png` (mẫu cạnh bản dựng) và từng `qa/slides/sNN.png`. Tối đa 3 vòng sửa; còn lỗi sau 3 vòng → báo người dùng chỗ nào và vì sao.

### Bước 9. Giao

```bash
python3 <skill>/scripts/deckkit.py export build/deck.html --out export [--pptx]
```

Giao: `deck.html` (trình chiếu: ← → / Space, F toàn màn hình), `deck.pdf`, ảnh `deck-sheet.png` để xem nhanh, và tóm tắt: số slide, layout đã dùng, những gì đã đổi theo order, giả định, chỗ còn `[cần số liệu]`. Người dùng muốn deck nằm trong Canva → đọc `references/canva-delivery.md` (ba lệnh `deckkit canva-layers` → `canva-upload` → `canva-code`, rồi áp từng trang bằng `edit-design-v2`, kiểm thumbnail và cảnh báo, commit). Báo kèm `edit_url` và team chứa design.

## Bảng tài liệu

| File | Đọc khi | Nội dung |
|---|---|---|
| `references/acquire.md` | Bước 2 | Lấy nguồn từ link/template Canva: MCP, export, chụp; giới hạn và bản quyền |
| `references/extraction.md` | Bước 3 | Giao thức extract 4 lượt, danh mục element/hiệu ứng phải bắt, cách đo, cổng coverage |
| `references/spec-format.md` | Bước 3 | Schema `tokens.json`, `layouts.json`, `components.md`, `rules.md`, `theme.css` + ví dụ |
| `references/order-merge.md` | Bước 4 | Bảng ưu tiên, thay font giữ nhịp chữ, thay màu theo vai trò, xử lý xung đột |
| `references/content.md` | Bước 5 | Lọc ý chính, tiêu đề, sức chứa, viết chữ slide tiếng Việt |
| `references/layout-system.md` | Bước 6 | Danh mục dạng slide, khớp nội dung ↔ layout, nhịp deck, phái sinh layout mới |
| `references/build.md` | Bước 7, 9 | Kiến trúc HTML/CSS, font tiếng Việt, ảnh, hiệu ứng, chuyển động, xuất file |
| `references/canva-delivery.md` | Bước 9, khi giao vào Canva | Đường lai ảnh nền + chữ Canva, lệnh `canva-*`, bẫy đã đo (NBSP, độ rộng font, hộp chữ), sửa tại chỗ trên bản sao mẫu |
| `references/qa.md` | Bước 8 | Mã lỗi QA và cách sửa, rubric review bằng mắt, danh sách AI slop, checklist chau chuốt |

## Khi bị chặn

- Link là trang thư viện template (`canva.com/templates/…`) → không có cách đọc tự động nào được phép; nhờ người dùng "Use this template" rồi gửi link design (hoặc tải file như dưới).
- Không đọc được link Canva (link riêng tư, không có MCP, không có trình duyệt) → nhờ người dùng tải về: **Share → Download → PDF Standard** (đo font/màu) và **PNG** (ảnh chuẩn) và nếu được **PPTX** (đo vị trí/hiệu ứng). Hướng dẫn chi tiết trong `acquire.md`.
- Chỉ có ảnh → vẫn làm được, nhưng font phải nhận diện bằng mắt; đưa 2–3 font ứng viên cho người dùng chọn và đánh dấu `estimated`.
- Font mẫu là font Canva không có bản web (font độc quyền/Pro) → tìm font thay gần nhất có hỗ trợ tiếng Việt, so mẫu chữ cạnh nhau trong specimen, xin người dùng chốt.
- Không chạy được Python/trình duyệt → vẫn theo đúng workflow, tự kiểm bằng checklist trong `qa.md`, và nói rõ QA tự động chưa chạy.
