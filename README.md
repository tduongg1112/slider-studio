# slider-studio

Skill dựng slide từ mẫu Canva: extract hệ thiết kế (token, component, layout, rule) → ghép order người dùng → lọc nội dung → dựng deck HTML 1920×1080 đa dạng bố cục → QA tự động → xuất PDF/PNG/PPTX hoặc đưa vào Canva (ảnh nền + chữ sửa được).

## Cài đặt

| Agent | Cách cài |
|---|---|
| Claude Code | Chép cả thư mục vào `~/.claude/skills/slider-studio/` (hoặc `.claude/skills/` của dự án) |
| Claude.ai / Claude app | Nén thư mục thành `.zip` → Settings → Capabilities → Skills → Upload |
| Codex / GPT agent | Chép vào `~/.codex/skills/slider-studio/` hoặc thư mục skills của agent; trỏ agent đọc `SKILL.md` |
| Antigravity / Gemini CLI / Cursor | Chép vào `.agents/skills/` (hoặc thư mục rules/skills của công cụ); nhắc agent "dùng skill slider-studio" |

Phụ thuộc cho script:

```bash
pip install python-pptx pymupdf pillow numpy playwright
python -m playwright install chromium   # hoặc đặt DECKKIT_CHROME=<đường dẫn Chrome>
```

Tuỳ chọn: LibreOffice (render PPTX khi không có PDF/PNG), Canva connector (MCP) để đọc, xuất và dựng design trực tiếp trong Canva.

## Cấu trúc

```
SKILL.md                    workflow 9 bước + 3 cổng xác nhận
references/acquire.md       lấy nguồn từ Canva (MCP, export, chụp)
references/extraction.md    giao thức extract 4 lượt, danh mục element, cổng coverage
references/spec-format.md   schema tokens.json / layouts.json / components.md / rules.md / theme.css
references/order-merge.md   ghép order: ưu tiên, thay font, thay màu, xung đột
references/content.md       lọc nội dung, tiêu đề, sức chứa, chữ tiếng Việt
references/layout-system.md archetype, nhịp deck, phái sinh layout
references/build.md         dựng HTML, font, ảnh, hiệu ứng, xuất file
references/canva-delivery.md giao vào Canva: ảnh nền + chữ Canva, lệnh canva-*, bẫy đã đo
references/qa.md            mã lỗi QA, review bằng mắt, danh sách AI slop, checklist
scripts/deckkit.py          ingest · specimen · sheet · qa · export · canva-layers · canva-upload · canva-code
assets/deck-template.html   stage cố định + điều hướng + chế độ QA/in
```

## Nguồn tham khảo

Ý tưởng được chọn lọc và điều chỉnh từ: [impeccable](https://github.com/pbakaus/impeccable) (craft floor, danh sách AI slop, extract theo mục đích, DESIGN.md), [frontend-slides](https://github.com/zarazhangrui/frontend-slides) (stage cố định 16:9, design.md cho template, chế độ mật độ), [agent-slides](https://github.com/mpuig/agent-slides) (template contract, comprehension gate, critique theo archetype/isomorphism), [anthropics/skills](https://github.com/anthropics/skills) (pptx, theme), [DESIGN.md spec](https://github.com/google-labs-code/design.md), tài liệu [Canva MCP](https://www.canva.dev/docs/mcp/), và hai skill nội bộ pancake-uiux-design (rule đánh số, chống AI slop, đưa phương án khi bị chê) và graphic-design (bố cục, màu, chữ).
