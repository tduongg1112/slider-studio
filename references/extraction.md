# Giao thức extract: bắt đủ mọi element

Extract không phải "tả cảm giác". Nó là **kiểm kê có hệ thống** rồi **gom nhóm**. Làm đúng 4 lượt, theo thứ tự. Mỗi lượt có đầu ra trên đĩa để lượt sau dựa vào, và để người dùng soát được.

Nguồn số liệu: `ingest/summary.md` (thống kê), `ingest/raw/pptx.json` / `pdf.json` (từng phần tử), `ingest/pages/pNN.png` (mắt nhìn). Khi số đo và mắt nhìn lệch nhau, **ảnh là sự thật về kết quả cuối**, file đo là sự thật về giá trị: tìm hiểu vì sao lệch (vd. chữ có hiệu ứng, ảnh có lớp phủ) rồi ghi lại.

## Lượt A: Kiểm kê từng trang → `style-spec/inventory.md`

Mở **từng** ảnh trang ở kích thước thật (không chỉ contact sheet). Với mỗi trang, lập bảng mọi thứ nhìn thấy, từ lớn đến nhỏ, theo lớp từ dưới lên:

```
## p03 — "Ba trụ cột" (3 cột card)
Nền: #F3EEE6 phẳng, không texture
| # | Lớp | Loại | Vị trí x,y,w,h (px/1920) | Thuộc tính đo được | Ghi chú |
| 1 | nền | rect | 0,0,1920,1080 | fill #F3EEE6 | |
| 2 | chữ | kicker | 120,120,~260,22 | Be Vietnam Pro 500 22px, UPPER, tracking .14em, #D9481F | |
| 3 | chữ | tiêu đề | 120,166,1300,86 | Fraunces 700 84px lh1.02 tr -.015em #1E1B18 | cách kicker 24px |
| 4 | khối | card ×3 | 120/693/1267,460,533,~300 | fill #FFF, bo 28, viền 2px #D8CFC2, không bóng, padding 48 | gap 40 |
| 5 | chữ | tiêu đề card | trong card | Fraunces 700 48px | |
| 6 | chữ | body | trong card | Be Vietnam Pro 400 30px lh1.45 #6B6259 | 2 dòng max |
| 7 | chrome | footer | 120,1014 / 1800 | Be Vietnam Pro 500 18px #6B6259 | trái: tên, phải: số trang 2 chữ số |
```

**Danh mục phải rà trên mỗi trang** (đánh dấu "không có" nếu không có; đừng bỏ qua dòng nào):

1. **Nền:** màu phẳng / gradient (góc, các điểm dừng) / ảnh full-bleed / texture (giấy, noise, grain, lưới) / lớp phủ (overlay màu, độ trong suốt) / chia mảng (split 2 màu, dải màu).
2. **Lưới & lề:** lề trái/phải/trên/dưới; số cột; gutter; trục căn (chữ căn trái theo một mép? căn giữa?); những đường căn lặp lại giữa các trang (`left_edges` trong summary).
3. **Chữ, mỗi vai trò:** font, weight, style (italic), size, line-height, tracking, case (UPPER/Title/sentence), màu, căn lề, độ rộng khối chữ (số ký tự mỗi dòng), số dòng tối đa, xử lý nhấn mạnh (đổi màu một từ, gạch chân, highlight nền, italic, đổi font), số thứ tự, bullet (ký tự, màu, khoảng thụt).
4. **Khối & khung:** card, panel, pill/tag, badge, nút, khung ảnh. Với mỗi loại: fill, viền (độ dày, màu, nét đứt), bo góc (từng góc nếu khác nhau), padding trong, bóng (offset x/y, blur, spread, màu, alpha), độ trong suốt, blur nền.
5. **Đường & phân cách:** rule ngang/dọc (độ dày, độ dài, màu, vị trí so với chữ), divider, khung viền slide, đường dẫn/connector, mũi tên.
6. **Hình trang trí:** hình học (tròn, blob, sóng, sao, chấm bi, sọc), đường vẽ tay, sticker, số lớn mờ phía sau, ký tự trang trí, pattern. Ghi: vị trí neo (góc nào, tràn mép?), kích thước so với slide, màu, xoay, lặp ở những trang nào.
7. **Ảnh:** khung (chữ nhật / bo góc / tròn / mask hình dạng / arch), tỉ lệ, cắt (crop) kiểu gì, xử lý màu (đen trắng, duotone, overlay, độ sáng), viền/bóng, ảnh tràn mép hay nằm trong lưới, mối quan hệ ảnh–chữ (chữ đè ảnh? cạnh ảnh?).
8. **Icon & minh hoạ:** bộ icon (nét / đặc / duotone), độ dày nét, kích thước, màu, có nền tròn/vuông không. Minh hoạ: phong cách (flat, 3D, line, isometric).
9. **Dữ liệu:** biểu đồ (loại, màu chuỗi, trục, lưới, nhãn số, chú thích), bảng (header, kẻ dòng, zebra, căn số), số lớn (KPI), timeline, quy trình.
10. **Chrome lặp lại:** logo (vị trí, cỡ), số trang (định dạng "03" / "3/12"), tên deck/chương, ngày, đường kẻ header/footer.
11. **Hiệu ứng & chuyển động** (nếu xem được bản trình chiếu/video hoặc người dùng mô tả): kiểu xuất hiện (fade, rise, wipe, typewriter), hướng, thời lượng, trễ theo thứ tự, chuyển trang. Không thấy thì ghi "không xác định" và chọn chuyển động tiết chế khớp tinh thần mẫu.
12. **Quy ước ngầm:** cái gì luôn đi cùng cái gì (kicker luôn trên tiêu đề; số trang chỉ ở slide nội dung; slide tối chỉ dùng cho trích dẫn…).

Cách đo nhanh trên ảnh khi không có số: ảnh trong `ingest/pages` đã ở 1920px, nên toạ độ pixel = toạ độ canvas. Dùng PIL đọc màu điểm, cắt vùng phóng to để nhìn bo góc/bóng; đo cao chữ hoa (cap height) rồi suy size: size ≈ cap height / 0.7 (sans) hoặc / 0.68 (serif), ghi `estimated`.

## Lượt B: Gom token → `tokens.json`

- **Màu:** gom các hex gần nhau (sai khác ≤ 6/255 mỗi kênh coi là một). Đặt tên theo **vai trò**, không theo sắc: `bg`, `bg-alt`, `surface`, `ink`, `ink-soft`, `muted`, `accent`, `accent-2`, `line`… Ghi tỉ lệ dùng (60/30/10) từ `pixel_palette_global` và `fill_colors`. Màu xuất hiện < 3 lần và không có vai trò → one-off (ghi vào coverage, không thành token).
- **Font:** mỗi family một vai trò (`display`, `body`, `mono`, `accent-script`…). Ghi weight thực dùng.
- **Thang chữ:** từ bảng "Thang chữ ứng viên", gom size chênh ≤ 2px. Mỗi bậc = một vai trò có tên (`display-hero`, `h1`, `h2`, `stat`, `quote`, `body-lg`, `body`, `caption`, `kicker`, `chrome`). Ghi tỉ lệ thang (vd. ~1.33). Kiểm: một vai trò = một bộ (font, weight, size, lh, tracking, case, màu) duy nhất; nếu mẫu dùng hai biến thể thì đặt hai tên.
- **Spacing:** đơn vị gốc (4 hoặc 8), thang thực dùng (từ `vertical_gaps_px` + đo lề + padding card + gap lưới), vùng an toàn (`safe`), số cột, gutter.
- **Hình dạng:** bo góc (theo từng loại khối), độ dày nét, bóng (chuỗi `box-shadow` đầy đủ), độ trong suốt overlay, blur.
- **Chuyển động:** easing, thời lượng, độ trễ bậc thang (nếu có).

## Lượt C: Gom component → `components.md`

Một phần tử thành component khi **lặp ≥ 2 lần với cùng mục đích** (impeccable: tách theo mục đích, không theo vẻ ngoài). Mỗi component ghi đủ **giải phẫu**:

```
### card-feature
Dùng ở: p03 (×3), p06 (×2)    Mục đích: một ý song song trong nhóm 2–4 ý
Cấu trúc: [tiêu đề h3] → 16 → [body 1–2 dòng] ; tuỳ chọn [icon 56px] ở trên, cách 24
Hộp: fill surface · viền 2px line · bo 28 · padding 48 · không bóng
Kích thước: rộng theo cột (span 4/12), cao tự do nhưng các card cùng hàng cao bằng nhau
Biến thể: card-feature--dark (fill forest, chữ bg) chỉ trên slide nền sáng, tối đa 1/hàng để nhấn
Không: lồng card trong card; thêm viền trái màu; icon emoji
CSS: .c-card-feature { … }   (viết trong theme.css)
```

Bắt buộc có (nếu mẫu có): khối tiêu đề slide (kicker + tiêu đề + mô tả), chrome (footer/số trang/logo), card/panel, pill/tag, rule, khối số liệu (KPI/stat), khối trích dẫn, khung ảnh, danh sách (bullet/đánh số), bảng, biểu đồ, trang trí đặc trưng (**signature element**: thứ làm mẫu này nhận ra ngay, như lưới giấy kẻ ô, vòng tròn tràn mép, chữ số khổng lồ mờ…).

## Lượt D: Gom layout & rule → `layouts.json`, `rules.md`

- **Layout:** mỗi trang mẫu khác cấu trúc = một layout. Hai trang chỉ khác nội dung = cùng layout (ghi cả hai trang vào `ref_pages`). Mỗi layout có: `archetype` (xem `layout-system.md`), các **vùng** (zone) với toạ độ px, vai trò type token, và **sức chứa** đo từ mẫu (số ký tự tối đa = độ dài chữ mẫu × 1.2, số dòng tối đa, số item). Ghi nền (sáng/tối), component dùng, trang trí, mật độ (thưa/vừa/dày).
- **Rule:** viết thành câu mệnh lệnh kiểm được, đánh số `R01…`. Gồm: rule căn lề, rule khoảng cách (vd. "tiêu đề → nội dung luôn 64px"), rule màu (accent ≤ 10% diện tích, chỉ một phần tử accent mỗi slide), rule chữ (tiêu đề không quá 2 dòng, kicker luôn UPPER tracking .14em), rule trang trí (signature element xuất hiện ở cover, section, closing; không ở slide dữ liệu), rule ảnh, rule nhịp (slide tối chỉ dùng cho quote/section). Đánh dấu rule nào là **signature** (vi phạm = mất nhận diện).
- **Style DNA** (đầu `rules.md`): 3–5 câu mô tả phong cách để người và AI khác hiểu nhanh: trào lưu (Swiss/International, editorial magazine, bento grid, neo-brutalism, Y2K, organic/soft, corporate minimal, glassmorphism, retro risograph…), chất liệu (giấy, kính, phẳng), cảm xúc, và 3–5 **"nhận diện bắt buộc"**.

## Cổng coverage → `coverage.md`

Lập bảng gộp từ inventory: mỗi dòng (trang, phần tử) → gán vào `token:<tên>` / `component:<tên>` / `layout:<id>.<zone>` / `one-off: <lý do>`. Yêu cầu:

- 100% dòng được gán. Không có dòng "chưa rõ".
- Mỗi màu, font, size trong `summary.md` (bảng Màu chữ, Màu khối, Thang chữ) đều đã có trong token hoặc ghi lý do bỏ (vd. "màu #C29E90 là pixel khử răng cưa, không phải màu thiết kế").
- Mỗi trang mẫu thuộc ít nhất một layout.

Thiếu → quay lại lượt tương ứng. Chỉ khi coverage đủ mới qua bước 4.

## Bẫy hay gặp

- **Khử răng cưa & nén ảnh** sinh màu lạ trong bảng pixel → chỉ tin màu có diện tích đáng kể hoặc có trong PDF/PPTX.
- **Font bị thay khi xuất PPTX** (Canva đổi font không có trên Office) → tin tên font trong PDF hơn PPTX.
- **Chữ trong ảnh** (tiêu đề được Canva rasterize vì có hiệu ứng) không có trong dữ liệu chữ → nhìn ảnh, ghi là chữ có hiệu ứng, mô tả hiệu ứng.
- **Trang trí là ảnh raster** (glow mờ, sunburst, blob gradient nằm trong PPTX dưới dạng PNG): màu đã "nướng" vào ảnh nên token không đổi được. Ghi vị trí, kích thước, độ mờ, độ trong suốt vào inventory. Order `recolor` → dựng lại bằng CSS (`radial-gradient` nhiều lớp + `filter: blur()`) theo đúng số đo, ghi là component `decor-*` phái sinh trong `components.md`. Chỉ dùng file ảnh gốc khi giữ màu mẫu và người dùng có quyền dùng ảnh đó.
- **Group lồng nhau** trong PPTX: vị trí con đã được quy đổi trong `pptx.json`; dùng `depth` để biết phần tử nào thuộc nhóm nào.
- **Một trang dài hơn 16:9** (Canva Doc/website) → không phải slide; hỏi người dùng có muốn chuyển sang khung 16:9 không.
- Mẫu **4:3, 1:1, 9:16**: ghi `meta.canvas` theo tỉ lệ thật và dựng stage theo tỉ lệ đó (đổi 1920×1080 trong template), không ép về 16:9 trừ khi được yêu cầu.
