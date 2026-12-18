# Lọc nội dung: đưa đúng phần lõi lên slide

Slide không phải tài liệu. Phần lõi lên slide, phần giải thích xuống ghi chú thuyết trình (`<aside class="notes">`), phần thừa bỏ đi. Làm theo 5 bước, ghi kết quả vào `content/outline.md`.

## 1. Tìm thông điệp

Trả lời trong 1 câu (≤ 25 từ): "Sau buổi này, khán giả cần **tin/làm** điều gì?". Mọi slide phải phục vụ câu này; slide không phục vụ → bỏ hoặc đưa vào phụ lục.

## 2. Dựng mạch

Chọn khung theo mục đích:
- **Thuyết phục / đề xuất:** Bối cảnh → Vấn đề (tại sao bây giờ) → Giải pháp → Bằng chứng → Kế hoạch → Kêu gọi hành động. (SCQA: Situation, Complication, Question, Answer.)
- **Báo cáo:** Kết luận trước (tóm tắt 1 slide) → các phần chứng minh → bước tiếp theo. (Kim tự tháp Minto: ý lớn trước, chi tiết sau.)
- **Giới thiệu / đào tạo:** Vì sao quan trọng → khái niệm → ví dụ → thực hành → tóm tắt.
- **Pitch:** Vấn đề → Giải pháp → Thị trường → Sản phẩm → Mô hình kinh doanh → Đội ngũ → Số liệu → Gọi vốn.

Deck ≥ 10 slide: chia 3–5 chương, mỗi chương mở bằng slide chuyển chương (nếu mẫu có layout section).

## 3. Viết tiêu đề nói ý

Tiêu đề là **kết luận** của slide, không phải nhãn chủ đề.
- Nhãn: "Doanh thu quý 3". Ý: "Doanh thu quý 3 tăng 24% nhờ kênh Zalo".
- Chế độ nói: tiêu đề ngắn được (≤ 8 từ) vì người nói bổ sung; vẫn phải là một ý.
- Chế độ đọc: tiêu đề câu đầy đủ (≤ 15 từ).
- Không tiêu đề dạng câu hỏi tu từ liên tiếp; không "Giới thiệu", "Tổng quan", "Kết luận" trơn (trừ agenda/closing khi mẫu làm vậy).

## 4. Cắt theo sức chứa

Mỗi layout trong `layouts.json` có `capacity`. Quy trình cho mỗi slide:
1. Xác định **hình dạng nội dung** (xem bảng dưới) → danh sách layout ứng viên.
2. Viết nội dung vào từng vùng; đếm ký tự/dòng/item.
3. Vượt sức chứa → theo thứ tự: (a) viết gọn lại (bỏ từ đệm, chuyển câu thành cụm danh từ/động từ), (b) chuyển chi tiết sang ghi chú, (c) tách thành 2 slide, (d) đổi layout có sức chứa lớn hơn **cùng hình dạng**. **Không bao giờ** thu nhỏ chữ dưới token hoặc nới khung.

Giới hạn mặc định khi mẫu không cho số (chế độ nói / đọc): tiêu đề 2 dòng; tối đa 3 / 5 ý; mỗi ý ≤ 12 / 20 từ; ≤ 45 / 110 từ mỗi slide.

## 5. Chọn hình thức theo hình dạng nội dung

| Nội dung là… | Thể hiện bằng | Tránh |
|---|---|---|
| 1 con số then chốt | Số lớn + 1 dòng ý nghĩa | Số nằm lẫn trong bullet |
| 2–4 số liệu cùng cấp | Hàng KPI (cùng cỡ, cùng đơn vị) | Biểu đồ cho 2 số |
| Xu hướng theo thời gian | Biểu đồ đường/cột, highlight 1 điểm | Bảng số dài |
| So sánh A vs B | 2 cột đối xứng / bảng so sánh | Bullet xen kẽ |
| Các bước tuần tự | Quy trình / timeline có số bước | Card lưới (mất thứ tự) |
| 2–4 ý song song cùng cấp | Card / cột đều nhau | Bullet dài |
| Một ý mạnh / tuyên bố | Statement slide, chữ lớn, nhiều khoảng trắng | Thêm hình cho "đỡ trống" |
| Trích dẫn / lời khách hàng | Quote layout + tên, vai trò | Ngoặc kép trang trí khổng lồ nếu mẫu không có |
| Cấu trúc / quan hệ | Sơ đồ (cây, ma trận 2×2, vòng) | Đoạn văn mô tả |
| Ảnh sản phẩm / con người | Ảnh lớn + chú thích ngắn | Ảnh nhỏ trong card cùng 3 ảnh khác |

Hình thức phải khớp quan hệ thật của nội dung: ý có thứ tự thì dùng quy trình, ý ngang hàng thì dùng cột đều; card đều nhau cho các ý không ngang hàng là sai.

## Viết chữ slide tiếng Việt

- Câu chủ động, động từ mạnh, bỏ "thì, là, mà, của việc, nhằm mục đích".
- Ý song song cùng cấu trúc ngữ pháp (cùng bắt đầu bằng động từ, hoặc cùng là cụm danh từ) và độ dài tương đương (chênh ≤ 30%).
- Không ghép "Text · Text", "A | B", "A / B" để nhồi hai ý vào một dòng; tách dòng hoặc dùng component.
- Số: `1.550.000 đ`, `24%`, `3,5 triệu`; ngày `18/12/2026`. Thống nhất một kiểu trên cả deck.
- Không viết hoa toàn bộ câu dài (chỉ kicker/nhãn ngắn nếu mẫu làm vậy).
- Tránh từ một âm tiết đứng một mình ở dòng cuối (dòng mồ côi): viết lại câu hoặc dùng `&nbsp;` giữa 2 từ cuối.
- Không bịa số liệu, tên khách hàng, trích dẫn. Thiếu thì `[cần số liệu: doanh thu Q3]`.

## outline.md

```
# Thông điệp: <1 câu>
Chế độ: nói · 12 slide · khán giả: ban giám đốc

## Chương 1 — Vì sao bây giờ
01 | cover | Nông sản sạch cho mọi gia đình | phụ đề: Báo cáo 2026
02 | big-number | 68% khách quay lại trong 30 ngày | ý: giao 2 giờ, đổi trả không lý do | notes: …
03 | three-up | Ba trụ cột tăng trưởng | [Nguồn] 40 nông trại VietGAP ; [Kho] chuỗi lạnh 4°C ; [Kênh] app, Zalo, cửa hàng
…
```
