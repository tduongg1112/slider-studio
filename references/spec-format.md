# Định dạng style-spec

`style-spec/` là **hợp đồng** giữa bước extract và bước dựng. Agent dựng deck (có thể là một AI khác, một phiên khác) chỉ được đọc spec này, không được tự "cảm" lại style từ ảnh. Vì vậy spec phải đủ để dựng lại mẫu mà không cần ảnh.

| File | Bắt buộc | Vai trò |
|---|---|---|
| `tokens.json` | ✔ | Giá trị máy đọc được: màu, font, thang chữ, spacing, bo góc, nét, bóng, chuyển động, ngưỡng QA |
| `components.md` | ✔ | Giải phẫu từng component + quy tắc dùng |
| `layouts.json` | ✔ | Danh mục layout: vùng, toạ độ, sức chứa, nền, component |
| `rules.md` | ✔ | Style DNA + rule đánh số R01… |
| `theme.css` | ✔ | Token → CSS variables, component → class `.c-*`, layout → class `.L-*` |
| `inventory.md`, `coverage.md` | ✔ | Bằng chứng extract (xem `extraction.md`) |
| `specimen.png`, `layouts-sheet.png` | ✔ | Ảnh duyệt cho người dùng |
| `tokens.order.json` | sau bước 4 | Bản token đã áp order |

## tokens.json

```json
{
  "meta": {
    "name": "Warm Editorial",
    "source": ["sources/mau-chinh.pdf", "sources/mau-chinh.pptx"],
    "canvas": {"w": 1920, "h": 1080},
    "mode": "speaker",
    "style_keywords": ["editorial magazine", "warm paper", "serif display", "flat + hairline"]
  },
  "colors": {
    "bg":      {"value": "#F3EEE6", "role": "nền slide sáng", "share": "60%", "source": "pdf"},
    "bg-dark": {"value": "#2F4B3A", "role": "nền slide quote/section", "share": "30%", "source": "pdf"},
    "surface": {"value": "#FFFFFF", "role": "nền card", "source": "pptx"},
    "ink":     {"value": "#1E1B18", "role": "tiêu đề, rule", "on": ["bg", "surface"], "source": "pdf"},
    "muted":   {"value": "#6B6259", "role": "body, chrome", "source": "pdf"},
    "accent":  {"value": "#D9481F", "role": "số lớn, kicker, 1 điểm nhấn/slide", "share": "≤10%", "source": "pdf"},
    "line":    {"value": "#D8CFC2", "role": "viền card", "source": "pptx"}
  },
  "fonts": {
    "display": {"family": "Fraunces", "fallback": "Georgia, serif", "weights": [400, 700],
                "import": "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,700&family=Be+Vietnam+Pro:wght@400;500;700&display=swap",
                "vietnamese": true, "source": "pdf"},
    "body":    {"family": "Be Vietnam Pro", "fallback": "sans-serif", "weights": [400, 500, 700], "vietnamese": true, "source": "pdf"}
  },
  "type": {
    "display-hero": {"font": "display", "size": 150, "weight": 700, "lineHeight": 0.95, "tracking": -0.02, "color": "ink", "maxLines": 3},
    "h1":     {"font": "display", "size": 84, "weight": 700, "lineHeight": 1.02, "tracking": -0.015, "color": "ink", "maxLines": 2},
    "stat":   {"font": "display", "size": 200, "weight": 700, "lineHeight": 0.9, "tracking": 0, "color": "accent", "sample": "68%"},
    "body":   {"font": "body", "size": 30, "weight": 400, "lineHeight": 1.45, "tracking": 0, "color": "muted", "measure": "28–45 ký tự/dòng"},
    "kicker": {"font": "body", "size": 22, "weight": 500, "lineHeight": 1, "tracking": 0.14, "case": "uppercase", "color": "accent"},
    "chrome": {"font": "body", "size": 18, "weight": 500, "lineHeight": 1, "tracking": 0, "color": "muted"}
  },
  "space": {"unit": 8, "scale": [8, 16, 24, 32, 40, 48, 64, 96, 120, 160],
            "safe": {"top": 100, "right": 120, "bottom": 50, "left": 120},
            "columns": 12, "gutter": 40,
            "rhythm": {"kicker→title": 24, "title→body": 40, "section-gap": 64}},
  "radius": {"card": 28, "pill": 999, "image": 0},
  "stroke": {"hair": 2, "rule": 3},
  "shadow": {"none": "none"},
  "motion": {"ease-out": "cubic-bezier(.16,1,.3,1)", "dur-md": "520ms", "stagger": "90ms", "style": "rise 24px + fade"},
  "qa": {"minFontPx": 20, "largeTextPx": 40, "maxWordsPerSlide": 45, "maxSizesPerSlide": 5,
         "maxSameLayoutRun": 2, "maxLayoutShare": 0.3, "allowColors": [], "allowFonts": []}
}
```

Quy ước:
- `type.*.color` và `colors.*.on` tham chiếu **tên** màu. `tracking` tính bằng em. `size` tính bằng px trên canvas 1920.
- `qa.maxWordsPerSlide` tính theo từ tiếng Anh. QA nhân với `qa.wordFactor[lang]` theo `<html lang>` của deck (mặc định `{"vi": 1.6}` vì tiếng Việt viết tách âm tiết), nên không tự nâng ngưỡng cho tiếng Việt ở đây.
- `source`: `pdf` | `pptx` | `mcp` | `pixel` | `estimated`. Giá trị `estimated` phải được nêu khi xin người dùng duyệt.
- `qa.minFontPx` mặc định 20 (chế độ nói) / 18 (chế độ đọc). Mẫu dùng chrome nhỏ hơn (vd. 14px số trang) → đánh dấu phần tử đó `data-chrome` thay vì hạ ngưỡng.
- Màu bán trong suốt cần cho overlay → thêm vào `qa.allowColors` hoặc dùng `color-mix()` trên token gốc.

## layouts.json

```json
{
  "layouts": [
    {
      "id": "stat-split",
      "name": "Số lớn + card giải thích",
      "archetype": "big-number",
      "ref_pages": ["p02"],
      "origin": "A:p02",
      "background": "bg",
      "density": "thưa",
      "use_for": "1 con số quan trọng + 1 lý do/diễn giải",
      "zones": [
        {"name": "stat", "type": "stat", "box": [120, 160, 760, 180], "capacity": {"maxChars": 5}},
        {"name": "rule", "component": "rule-short", "box": [120, 380, 120, 3]},
        {"name": "caption", "type": "body", "box": [120, 420, 700, 130], "capacity": {"maxChars": 90, "maxLines": 3}},
        {"name": "card", "component": "card-feature", "box": [1080, 200, 720, 300],
         "children": {"title": {"type": "h1", "size": 56, "maxChars": 28}, "body": {"type": "body", "maxChars": 60}, "tag": {"component": "pill", "maxChars": 12}}}
      ],
      "chrome": ["footer"],
      "decor": [],
      "variants": ["card bên trái, số bên phải (đảo chiều) khi slide trước cũng neo trái"],
      "rules": ["R04", "R09"],
      "dont": ["thêm số thứ hai cạnh số chính"]
    }
  ]
}
```

- `box` = `[x, y, w, h]` px trên canvas. Vùng có chiều cao tự do ghi `h` là **tối đa**.
- `capacity` đo từ mẫu: `maxChars ≈ độ dài chữ mẫu × 1.2` (làm tròn), `maxLines` theo số dòng vừa với `h` ở line-height của token. Đây là ngưỡng **cứng** khi lọc nội dung.
- `archetype` lấy từ danh mục trong `layout-system.md`; một archetype có thể có nhiều layout.
- Layout phái sinh (không có trang mẫu) ghi `"derived_from": "<id gốc>"` + `"why"`.

## components.md

Mỗi component một mục, theo mẫu trong `extraction.md` (Dùng ở / Mục đích / Cấu trúc / Hộp / Kích thước / Biến thể / Không / CSS). Đặt tên class `.c-<tên>`; trạng thái/biến thể `.c-<tên>--<biến thể>`.

## rules.md

```
# Style DNA
Editorial tạp chí trên nền giấy ấm. Tiêu đề serif lớn, nặng, tracking âm; body sans nhẹ, nhiều khoảng thở.
Phẳng hoàn toàn: không bóng, không gradient; phân cấp bằng cỡ chữ, rule đen ngắn và card trắng viền mảnh.
Nhận diện bắt buộc: (1) serif 700 tracking âm cho mọi tiêu đề; (2) kicker cam UPPER giãn chữ; (3) khối xanh rừng tràn mép; (4) số trang 2 chữ số ở footer.

# Rules
R01 [signature] Mọi tiêu đề dùng type h1/display-hero; không tiêu đề sans.
R02 Lề trái nội dung luôn 120px; mọi khối chữ căn trái theo mép này trừ layout quote.
R03 Kicker → tiêu đề 24px; tiêu đề → nội dung ≥ 40px.
R04 Accent chỉ cho 1 phần tử mỗi slide (số lớn HOẶC kicker HOẶC pill), ≤ 10% diện tích.
...
```

Rule phải **kiểm được** bằng mắt hoặc bằng số. "Thiết kế tinh tế" không phải rule; "khoảng cách giữa card 40px" là rule.

## theme.css

Sinh từ tokens.json + components.md + layouts.json. Ba khối, đúng thứ tự, để dán vào `deck-template.html`:

```css
/* TOKENS */
:root{
  --color-bg:#F3EEE6; --color-bg-dark:#2F4B3A; --color-surface:#FFFFFF; --color-ink:#1E1B18;
  --color-muted:#6B6259; --color-accent:#D9481F; --color-line:#D8CFC2;
  --font-display:'Fraunces',Georgia,serif; --font-body:'Be Vietnam Pro',sans-serif;
  --s-1:8px; --s-2:16px; --s-3:24px; --s-4:32px; --s-5:40px; --s-6:48px; --s-8:64px; --s-12:96px;
  --safe-x:120px; --safe-top:100px; --safe-bottom:50px;
  --r-card:28px; --r-pill:999px; --stroke-hair:2px; --stroke-rule:3px;
  --ease-out:cubic-bezier(.16,1,.3,1); --dur-md:520ms; --stagger:90ms;
}
/* TYPE (mỗi vai trò = 1 class .t-*) */
.t-h1{font:700 84px/1.02 var(--font-display);letter-spacing:-.015em;color:var(--color-ink)}
.t-kicker{font:500 22px/1 var(--font-body);letter-spacing:.14em;text-transform:uppercase;color:var(--color-accent)}
/* COMPONENTS */
.c-card-feature{background:var(--color-surface);border:var(--stroke-hair) solid var(--color-line);border-radius:var(--r-card);padding:var(--s-6)}
/* LAYOUTS */
.L-stat-split .z-stat{position:absolute;left:120px;top:160px;width:760px}
```

Kiểm trước khi dùng: `grep -E '#[0-9A-Fa-f]{3,6}|rgb' theme.css` chỉ được trả về dòng trong `:root`.
