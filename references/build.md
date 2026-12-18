# Dựng deck

Đầu ra mặc định: **một file HTML** trình chiếu được (stage cố định 1920×1080, tự co theo màn hình), xuất được PDF/PNG/PPTX ảnh. HTML cho phép kiểm soát pixel, hiệu ứng, font web và QA tự động; đó là lý do chọn nó thay vì dựng thẳng PPTX.

## Kiến trúc file

Bắt đầu từ `assets/deck-template.html`. Thay các chỗ `{{…}}`:

| Chỗ | Lấy từ |
|---|---|
| `{{GOOGLE_FONTS_CSS2_URL}}` | `fonts.*.import` (gộp một URL css2 cho mọi family + weight thực dùng) |
| `/* {{TOKENS}} */` | khối `:root` trong `theme.css` (bản đã áp order) |
| `/* {{COMPONENTS}} */` | khối TYPE + COMPONENTS trong `theme.css` |
| `/* {{LAYOUTS}} */` | khối LAYOUTS trong `theme.css` |
| `{{SLIDES}}` | các `<section class="slide">` sinh từ `deck-plan.json` |

Không sửa khối "STAGE CỐ ĐỊNH". Không thêm framework CSS/JS. Ảnh để trong `build/assets/` (đường dẫn tương đối) hoặc nhúng base64 nếu cần một file duy nhất.

## Quy tắc viết slide

```html
<section class="slide L-stat-split" id="s02" data-layout="stat-split" data-ref="p02">
  <div class="z-stat t-stat reveal" style="--d:0">68%</div>
  <div class="z-rule c-rule-short reveal" style="--d:1" data-qa-ignore></div>
  <p class="z-caption t-body reveal" style="--d:2">Khách quay lại mua lần hai trong 30 ngày đầu</p>
  <div class="z-card c-card-feature reveal" style="--d:3" data-box>
    <h2 class="t-h1 t-h1--card">Vì sao họ quay lại?</h2>
    <p class="t-body">Giao trong 2 giờ, đổi trả không cần lý do</p>
    <span class="c-pill">Dịch vụ</span>
  </div>
  <footer class="c-footer" data-chrome><span>Tên deck</span><span>02</span></footer>
  <aside class="notes">Nhấn vào con số…</aside>
</section>
```

1. **Chỉ dùng class** `t-*` (chữ), `c-*` (component), `L-*`/`z-*` (layout/vùng). Thuộc tính `style` inline chỉ dành cho biến (`--d`, `--span`) hoặc toạ độ phái sinh ghi rõ trong layout; **không** viết màu, font, cỡ chữ inline.
2. Toạ độ vùng lấy từ `layouts.json`. Ưu tiên định vị vùng bằng `position:absolute` theo `box` (giống Canva) cho khối lớn; bên trong vùng dùng flex/grid với `gap` từ thang spacing.
3. Card cùng hàng cao bằng nhau (`align-items: stretch`); nội dung căn theo cùng đường chân (baseline) nếu mẫu làm thế.
4. Tiêu đề có `text-wrap: balance` (template đã đặt). Kiểm bằng mắt chỗ ngắt dòng tiếng Việt: không tách cụm từ cố định ("Hà / Nội", "tăng / trưởng"); dùng `&nbsp;` hoặc `<span class="nowrap">`.
5. Thuộc tính cho QA: `data-box` (khung chứa chữ không có nền/viền), `data-chrome` (số trang, footer: được nhỏ hơn ngưỡng), `data-bleed` (cố ý tràn mép), `data-allow-overlap` (cố ý chồng, vd. chữ đè ảnh), `data-contrast-ok` (đã kiểm bằng mắt: hạ `LOW_CONTRAST` thành thông tin), `data-qa-ignore` (trang trí thuần), `data-qa-allow-sep` (mẫu thật sự ghép ý bằng dấu `·`), `data-canva-skip` (khi giao Canva, giữ chữ này trong ảnh nền).
6. Ghi chú thuyết trình trong `<aside class="notes">` (xuất sang PPTX notes và Canva speaker notes).
7. `<html lang>` đúng ngôn ngữ nội dung: QA dựa vào đó để tính ngưỡng mật độ (tiếng Việt đếm theo âm tiết).

## Font

- Chỉ family trong token. Google Fonts css2 tự kèm subset tiếng Việt nếu font có; font không có subset `vietnamese` sẽ vỡ dấu → đã phải loại ở bước 4.
- Font không có trên Google Fonts (font người dùng sở hữu): đặt file `.woff2` vào `build/assets/fonts/`, khai báo `@font-face` với `font-display: block` (tránh nháy font fallback khi chụp).
- Không dùng font hệ thống (Arial, Segoe, SF) làm font hiển thị, trừ khi mẫu dùng đúng font đó.
- Tinh chỉnh chữ: `font-kerning: normal`; số liệu căn cột dùng `font-variant-numeric: tabular-nums`; tiêu đề lớn tracking theo token (thường âm); chữ UPPER nhỏ luôn có tracking dương.

## Ảnh

- Ảnh người dùng → `build/assets/`, tối ưu kích thước gấp ~1.5× kích thước hiển thị (không nhỏ hơn: QA báo `IMG_UPSCALED`).
- Khung ảnh theo component mẫu (bo góc, mask, tỉ lệ). Dùng `object-fit: cover` + `object-position` chọn tâm chủ thể (mặt người, sản phẩm), không để cắt mất đầu.
- Xử lý màu ảnh theo mẫu (grayscale, duotone bằng `mix-blend-mode` + lớp màu token, overlay gradient token) để mọi ảnh cùng một "phim".
- Chữ trên ảnh: lớp phủ (overlay) đủ tối/sáng để đạt contrast; đánh dấu `data-contrast-ok` sau khi kiểm bằng mắt.
- Không có ảnh → không tự chèn ảnh stock/AI. Dùng layout không cần ảnh hoặc khối màu/hình học theo mẫu.

## Icon & biểu đồ

- Icon: một bộ duy nhất khớp mẫu (nét/đặc, độ dày). Mẫu không có icon → hạn chế dùng; nếu cần, dùng bộ nét mảnh như Lucide/Phosphor dạng SVG inline, độ dày nét = `stroke.hair`, màu token. Không dùng emoji hay ký tự Unicode thay icon.
- Biểu đồ: SVG inline vẽ tay hoặc sinh bằng script, theo quy tắc phái sinh trong `layout-system.md` (màu trung tính + 1 điểm nhấn accent, nhãn trực tiếp thay chú thích khi có thể, không lưới nền dày, không 3D, không bóng). Số trên biểu đồ phải khớp nội dung người dùng.

## Hiệu ứng chuyển động

- Theo `tokens.motion` đã extract. Mẫu không có thông tin → mặc định tiết chế: các khối `.reveal` hiện dần + trượt 24px, trễ bậc thang 90ms, easing ease-out mũi số mũ; chuyển slide tức thì.
- **Một khoảnh khắc có chủ đích mỗi slide**: thường là nhân vật chính xuất hiện cuối hoặc đầu. Không cho mọi phần tử cùng bay vào như nhau trên mọi slide.
- Hiệu ứng đặc biệt (đếm số chạy lên, vẽ đường biểu đồ, wipe ảnh) chỉ khi mẫu có tinh thần đó hoặc người dùng yêu cầu; tôn trọng `prefers-reduced-motion` (template đã có).
- QA/xuất PDF tự tắt chuyển động (class `qa-mode`), nên trạng thái cuối của mọi phần tử phải là trạng thái thiết kế đúng.

## Quy trình dựng theo đợt

1. Dựng slide 1–3 (thường gồm cover + 2 layout khác nhau) → chạy `deckkit qa` → xem ảnh → sửa hệ (theme.css) chứ không sửa vá từng slide.
2. Khi 3 slide đầu đạt, dựng tiếp từng đợt 3–5 slide, mỗi đợt chạy QA.
3. Lỗi lặp ở nhiều slide → sửa trong component/layout, không thêm `style` inline.

## Xuất file

```bash
python3 <skill>/scripts/deckkit.py export build/deck.html --out export --pptx
```

- `deck.pdf`: 1 trang/slide, đúng 1920×1080, giữ hình dáng chữ và màu. Dùng để gửi, in. **Font trong PDF thành Type3 không tên** khi deck dùng font biến thiên (variable), mà Google Fonts css2 trả font biến thiên cả khi chỉ xin vài weight cụ thể (đo 18/12/2026: Fraunces và Inter đều thành Type3). Nhìn thì không sao, nhưng mở PDF bằng Canva/Illustrator hay `deckkit ingest` lại sẽ mất tên font. Cần PDF giữ tên font → khai báo `@font-face` trỏ tới file font **tĩnh** (thư mục `static/` trong gói tải của Google Fonts) thay cho link css2. Muốn đưa deck vào Canva thì không đi qua PDF, xem `canva-delivery.md`.
- `png/slide-NN.png`: ảnh từng slide.
- `deck-image.pptx`: mỗi slide là ảnh full-bleed + speaker notes. Trình chiếu bằng PowerPoint/Keynote/Google Slides đúng 100% thiết kế, nhưng **không sửa chữ được**. Người dùng cần PPTX sửa được → dựng lại bằng kỹ năng PPTX chuyên dụng (vd. skill `pptx`) dùng chính `tokens.json` + `layouts.json` làm spec; báo trước là hiệu ứng CSS (blend, mask, blur) sẽ bị đơn giản hoá.
- Mẫu không phải 16:9: đổi `1920px`/`1080px` trong khối STAGE của template theo `meta.canvas`, và chạy `qa`/`export` với biến môi trường `DECKKIT_CANVAS=<W>x<H>` (vd. `DECKKIT_CANVAS=1080x1350`).

## Giao về Canva (tuỳ chọn)

Đọc `references/canva-delivery.md`. Tóm tắt: mặc định đi đường **lai**, tức mỗi slide là ảnh nền (đã ẩn chữ) cộng các khung chữ Canva thật dựng đúng toạ độ, font, màu, chỗ xuống dòng, kèm speaker notes. Ba lệnh `deckkit canva-layers` → `canva-upload` → `canva-code` làm phần cơ học; agent áp mã từng trang bằng `edit-design-v2`, xem thumbnail và cảnh báo, rồi commit. Đẩy PDF qua `create-upload-url` không tạo ra design.

Để bước này nhẹ, khi dựng HTML nên:
- Chọn font có cả trên Google Fonts lẫn Canva (kiểm bằng `search_fonts` trước khi chốt order).
- Viết nhãn biểu đồ người dùng có thể muốn sửa bằng HTML, không bằng `<svg><text>` (chữ SVG nằm lại trong ảnh nền).
- Chữ hiệu ứng (gradient, xoay, số trang trí khổng lồ) sẽ tự nằm trong ảnh nền; muốn giữ chữ nào làm ảnh thì gắn `data-canva-skip`.
