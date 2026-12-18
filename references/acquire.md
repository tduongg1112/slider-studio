# Lấy nguồn mẫu từ Canva

Mục tiêu: có đủ **ảnh từng trang** (để nhìn) và **dữ liệu đo** (để lấy số chính xác). Ảnh thôi là chưa đủ cho người kỹ về UI: font, size, tracking, màu chính xác và hiệu ứng nằm trong PDF/PPTX.

## Bảng nguồn và thứ nó cho

| Nguồn | Font & size | Màu chính xác | Vị trí/khung | Hiệu ứng (bóng, trong suốt, gradient) | Ảnh/asset gốc | Ghi chú |
|---|---|---|---|---|---|---|
| **PDF** (Download → PDF Standard) | Có (tên font thật, size) | Có (chữ + hình vector) | Có (bbox) | Một phần | Ảnh raster nhúng | Nguồn đo chữ tốt nhất. Chữ có hiệu ứng đặc biệt có thể thành outline. |
| **PPTX** (Download → PowerPoint) | Có | Có | Có (kể cả group) | Có: bóng, alpha, gradient, bo góc, nét | Có, tách được | Nguồn đo element tốt nhất. Canva có thể đổi font không có trên Office. |
| **PNG** từng trang (Download → PNG) | Không | Gần đúng (pixel) | Đo bằng mắt | Nhìn thấy | Không | Bắt buộc để so sánh trực quan. |
| **Canva MCP** | Không | Không | Có (khung chữ) | Không | Danh sách ảnh (asset_id) | Đọc text, thumbnail, notes, và **export** ra PDF/PPTX/PNG thay người dùng. |
| Link xem công khai + công cụ trình duyệt thật | Không | Pixel | Pixel | Nhìn thấy | Không | Dự phòng cuối, chỉ với link `/view` của một design. |

**Kết hợp tốt nhất:** PDF + PNG (+ PPTX nếu được). Chạy `deckkit ingest` với cả thư mục: script tự lấy PPTX cho hình khối, PDF cho chữ, PNG làm ảnh chuẩn.

## Trước hết: link thuộc loại nào

| Link | Làm gì |
|---|---|
| `canva.com/design/<ID>/…` (edit/view) | ID là đoạn sau `/design/`, khớp `/design/(D[A-Za-z0-9_-]{10})/`. Đi đường A. |
| `canva.link/…`, `canva.com/d/…` (link rút gọn) | `resolve-shortlink` → ID → đường A. |
| `canva.com/templates/<EA…>/…` (thư viện template) | **Không** đọc được bằng MCP. Đừng WebFetch hay `curl` trang này: Canva trả 403 cho truy cập tự động, và giả User-Agent trình duyệt để lách bị chế độ auto coi là truy cập trái phép (đã bị chặn ngày 18/12/2026). Hỏi người dùng ngay trong tin hỏi gộp ở bước 1: *"Bạn bấm **Use this template** (Canva tạo một bản design trong tài khoản bạn), rồi gửi mình link của bản đó."* |
| Chỉ có tên mẫu | `search-designs` (sắp theo `modified_descending`), xác nhận với người dùng đúng design nào. |

Bản "Use this template" nằm trong team đang mở lúc bấm. Design làm việc tạo về sau bằng `copy-design` cũng nằm cùng team đó, nên ghi lại để báo người dùng chỗ tìm.

## Đường A: Canva MCP (Canva connector)

Công cụ dùng được (tên đúng ngày 18/12/2026): `search-designs`, `resolve-shortlink`, `read-design`, `get-export-formats`, `export-design`, `copy-design`, `edit-design-v2`, `create-upload-url`.

1. `read-design(design_id, filter: {fields: ["design_metadata", "page_metadata", "design_content", "thumbnails", "presenter_notes"], thumbnail_pages: [1…N]})` → số trang, kích thước, toàn bộ chữ (để biết cấu trúc nội dung mẫu và độ dài chữ mỗi vùng), notes, thumbnail. Chỉ đọc, không mở transaction.
2. `get-export-formats` rồi `export-design` ba lần: `{type: "pdf", export_quality: "regular"}`, `{type: "pptx"}`, `{type: "png", width: 1920, height: 1080}`. Mỗi lần trả URL tải có ký (`export-download.canva.com`, hết hạn sau ít phút): tải ngay về `sources/` (`curl -s -o sources/mau.pdf "<url>"`), PNG nhiều trang trả nhiều URL.
3. Lưu phần khung chữ của bước 1 thành `ingest/raw/canva_frames.json` để đối chiếu vị trí vùng khi viết `layouts.json`.

Giới hạn: MCP chỉ đọc design người dùng có quyền; không trả font/màu (lấy từ PDF/PPTX); muốn sửa thì xem `canva-delivery.md`.

## Đường B: người dùng tự tải file (không có MCP)

Gửi hướng dẫn ngắn này:

> Trong Canva, mở design → **Share** → **Download**:
> 1. File type **PDF Standard** → Download.
> 2. File type **PNG**, chọn tất cả trang → Download (file zip).
> 3. (Nếu được) File type **PowerPoint (PPTX)** → Download.
> Gửi cả 3 file cho mình.

Mẫu là template trong thư viện Canva → bấm "Use this template" trước rồi mới tải.

## Đường C: chỉ có link xem công khai

Chỉ khi có công cụ trình duyệt thật (người dùng điều khiển được, không giả danh): mở link `.../view` của **một design**, chuyển chế độ trình chiếu hoặc cuộn từng trang, chụp mỗi trang ở **1920×1080** (viewport đúng tỉ lệ, ẩn thanh công cụ), lưu `sources/pNN.png`. Trang bị chặn, đòi đăng nhập hoặc là trang thư viện template → dừng, xin người dùng file (đường B). Không dùng script tải HTML của canva.com.

## Nhiều mẫu

- Chỉ định **mẫu chính**: token (font, màu, spacing, bo góc, hiệu ứng) lấy từ mẫu chính.
- Mẫu phụ chỉ đóng góp **layout** hoặc **component** được nêu rõ; khi đưa vào phải dựng lại bằng token của mẫu chính. Ghi `origin: "B:p07"` trong `layouts.json`.
- Hai mẫu xung đột (khác font, khác bo góc) mà người dùng không nói mẫu nào chính → hỏi một câu, đề xuất mẫu có nhiều layout hơn làm chính.

## Bản quyền & tài sản

- Style (bố cục, màu, kiểu chữ) học được thoải mái. **Ảnh, minh hoạ, icon, sticker** trong mẫu có thể là tài sản Canva Pro hoặc của tác giả: chỉ tái sử dụng file trong `ingest/assets/` khi người dùng xác nhận họ có quyền (vd. design của chính họ, hoặc dùng trong Canva). Mặc định dùng ảnh người dùng cung cấp; thiếu ảnh thì dùng khối màu/hình học theo ngữ pháp mẫu, không tự tạo ảnh AI trừ khi được yêu cầu.
- Logo/thương hiệu: chỉ dùng logo người dùng đưa.

## Sau khi có nguồn

```bash
python3 <skill>/scripts/deckkit.py ingest sources/ --out ingest
```

Kiểm: số trang trong `ingest/pages/` khớp design; `summary.md` có tên font thật (không phải chỉ `Type3 …`). Font hiện `Type3` hoặc toàn chữ bị thành outline → PDF không mang tên font: dùng PPTX, hoặc nhận diện bằng mắt.
