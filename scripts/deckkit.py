#!/usr/bin/env python3
"""deckkit: bộ công cụ đo đạc cho skill slider-studio.

Subcommands
  ingest   <sources...> --out DIR       Đọc PPTX / PDF / PNG|JPG (file hoặc thư mục) xuất từ Canva,
                                         render trang về 1920px, dump font/size/màu/hình khối/ảnh,
                                         gom thống kê (summary.json + summary.md) và contact sheet.
  sheet    <images...> --out FILE       Ghép ảnh thành contact sheet có nhãn.
  specimen <tokens.json> --out DIR      Dựng bảng style (specimen.html + specimen.png) từ tokens.
  qa       <deck.html> --tokens FILE --out DIR [--refs DIR]
                                         Render từng slide, đo lỗi tràn/chồng/lệch token/contrast/
                                         mật độ/lặp layout; xuất report.md, report.json, ảnh từng slide.
  export   <deck.html> --out DIR [--pptx] Xuất PDF (1 trang / slide), PNG từng slide, tuỳ chọn PPTX ảnh.
  canva-layers <deck.html> --out DIR    Tách deck cho Canva: bg/bg-NN.png (slide đã ẩn chữ) + layers.json
                                         (khối chữ: toạ độ, run, căn lề, chỗ xuống dòng thật, notes).
  canva-upload <ảnh> --url URL --media FILE
                                         POST ảnh lên uploadUrl (công cụ MCP create-upload-url), ghi mediaId.
  canva-code   <DIR> --media FILE [--font 'Fraunces=Fraunces@1.25'] [--title T] [--clear-first-page] [--add-pages]
                                         Sinh code/sNN.js cho edit-design-v2 + plan.md (dự báo chỗ dễ chồng).

Mọi kích thước quy về hệ toạ độ canvas 1920×1080 px (đổi bằng biến môi trường DECKKIT_CANVAS=WxH) để so sánh được giữa các nguồn.
Phụ thuộc: python-pptx, pymupdf, pillow, numpy, playwright (+ Chrome/Chromium). Thiếu thư viện nào
thì lệnh liên quan báo rõ cách cài; các lệnh khác vẫn chạy.
"""
from __future__ import annotations

import argparse
import colorsys
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

CANVAS_W, CANVAS_H = 1920, 1080
if os.environ.get("DECKKIT_CANVAS"):  # vd. DECKKIT_CANVAS=1080x1350 cho mẫu không phải 16:9
    CANVAS_W, CANVAS_H = (int(v) for v in os.environ["DECKKIT_CANVAS"].lower().split("x"))
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp"}


# ----------------------------------------------------------------------------- helpers

def need(mod: str, pip_name: str | None = None):
    try:
        return __import__(mod)
    except ImportError:
        sys.exit(f"[deckkit] Thiếu thư viện '{mod}'. Cài: pip install {pip_name or mod}")


def hexify(rgb) -> str:
    r, g, b = [max(0, min(255, int(round(v)))) for v in rgb[:3]]
    return f"#{r:02X}{g:02X}{b:02X}"


def hex_to_rgb(h: str):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rel_lum(rgb):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b) -> float:
    la, lb = rel_lum(a), rel_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def color_dist(a, b) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a[:3], b[:3])))


def cluster_values(values, tol):
    """Gom các số gần nhau (sai lệch <= tol). values: list[(value, weight)] -> list[(center, weight)]."""
    out = []
    for v, w in sorted(values):
        if out and abs(v - out[-1][0]) <= tol:
            c, cw = out[-1]
            out[-1] = ((c * cw + v * w) / (cw + w), cw + w)
        else:
            out.append((v, w))
    return sorted(out, key=lambda x: -x[1])


def split_font(name: str):
    """'ABCDEF+Montserrat-BoldItalic' -> ('Montserrat', 'BoldItalic')."""
    if not name:
        return ("?", "")
    name = re.sub(r"^[A-Z]{6}\+", "", name)
    if name.startswith("Type3"):
        return ("Type3 (glyph nhúng, mất tên: nhận diện bằng mắt)", "")
    fam, style = name, ""
    if "-" in name:
        fam, style = name.split("-", 1)
    elif "," in name:
        fam, style = name.split(",", 1)
    fam = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", fam).strip()
    for suf in ("MT", "PS", "Std", "Pro"):
        pass
    return fam, style


WEIGHT_WORDS = [("thin", 100), ("extralight", 200), ("ultralight", 200), ("light", 300),
                ("regular", 400), ("book", 400), ("medium", 500), ("semibold", 600),
                ("demibold", 600), ("extrabold", 800), ("ultrabold", 800), ("bold", 700),
                ("black", 900), ("heavy", 900)]


def style_weight(style: str, bold_flag=False) -> int:
    s = style.lower().replace(" ", "").replace("-", "")
    for word, w in WEIGHT_WORDS:
        if word in s and not (word == "bold" and ("semibold" in s or "extrabold" in s or "demibold" in s)):
            return w
    return 700 if bold_flag else 400


def save_json(obj, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


# ----------------------------------------------------------------------------- contact sheet

def contact_sheet(images, out: Path, labels=None, cols=4, thumb_w=480, title=None):
    from PIL import Image, ImageDraw, ImageFont
    images = [Path(p) for p in images]
    if not images:
        return None
    labels = labels or [p.stem for p in images]
    thumbs = []
    for p in images:
        im = Image.open(p).convert("RGB")
        r = thumb_w / im.width
        thumbs.append(im.resize((thumb_w, max(1, int(im.height * r)))))
    th = max(t.height for t in thumbs)
    pad, lab_h = 16, 28
    top = 44 if title else 0
    rows = math.ceil(len(thumbs) / cols)
    W = cols * thumb_w + (cols + 1) * pad
    H = top + rows * (th + lab_h) + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), (32, 32, 36))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 16)
        tfont = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
    except OSError:
        font = tfont = ImageFont.load_default()
    if title:
        d.text((pad, 12), title, fill=(240, 240, 240), font=tfont)
    for i, (t, lab) in enumerate(zip(thumbs, labels)):
        r, c = divmod(i, cols)
        x = pad + c * (thumb_w + pad)
        y = top + pad + r * (th + lab_h + pad)
        sheet.paste(t, (x, y))
        d.text((x, y + t.height + 5), str(lab), fill=(220, 220, 220), font=font)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


# ----------------------------------------------------------------------------- pixel palette

def pixel_palette(png: Path, k=8):
    from PIL import Image
    im = Image.open(png).convert("RGB")
    im.thumbnail((480, 480))
    q = im.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: k * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    out = []
    for c, idx in counts:
        rgb = pal[idx * 3: idx * 3 + 3]
        out.append({"hex": hexify(rgb), "pct": round(100 * c / total, 1)})
    # nền: màu phổ biến ở 4 dải mép
    w, h = im.size
    edge = [im.getpixel((x, y)) for x in range(0, w, 6) for y in (1, h - 2)] + \
           [im.getpixel((x, y)) for y in range(0, h, 6) for x in (1, w - 2)]
    bg = Counter(hexify(p) for p in edge).most_common(1)[0][0]
    return {"colors": out, "edge_bg": bg}


# ----------------------------------------------------------------------------- PPTX ingest

def _emu_px(v, scale):
    return round(v * scale, 1) if v is not None else None


def _xml_color(el, ns):
    """Đọc màu từ một node chứa srgbClr/schemeClr/prstClr (+alpha)."""
    if el is None:
        return None
    for tag in ("srgbClr", "schemeClr", "prstClr", "sysClr"):
        c = el.find(f"a:{tag}", ns)
        if c is not None:
            val = c.get("val") if tag != "sysClr" else c.get("lastClr")
            alpha = c.find("a:alpha", ns)
            res = {"hex" if tag in ("srgbClr", "sysClr") else tag: ("#" + val.upper()) if tag in ("srgbClr", "sysClr") else val}
            if alpha is not None:
                res["alpha"] = round(int(alpha.get("val")) / 100000, 3)
            for mod in ("lumMod", "lumOff", "tint", "shade"):
                m = c.find(f"a:{mod}", ns)
                if m is not None:
                    res[mod] = int(m.get("val"))
            return res
    return None


def _fill_from_sppr(sppr, ns):
    if sppr is None:
        return None
    if sppr.find("a:noFill", ns) is not None:
        return {"type": "none"}
    sf = sppr.find("a:solidFill", ns)
    if sf is not None:
        return {"type": "solid", **(_xml_color(sf, ns) or {})}
    gf = sppr.find("a:gradFill", ns)
    if gf is not None:
        stops = []
        for gs in gf.findall("a:gsLst/a:gs", ns):
            stops.append({"pos": int(gs.get("pos", 0)) / 1000, **(_xml_color(gs, ns) or {})})
        lin = gf.find("a:lin", ns)
        return {"type": "gradient", "stops": stops,
                "angle": int(lin.get("ang", 0)) / 60000 if lin is not None else None,
                "path": gf.find("a:path", ns).get("path") if gf.find("a:path", ns) is not None else None}
    if sppr.find("a:blipFill", ns) is not None:
        return {"type": "image"}
    return None


def _effects(sppr, ns, scale):
    if sppr is None:
        return None
    eff = sppr.find("a:effectLst", ns)
    if eff is None or len(eff) == 0:
        return None
    out = []
    for e in eff:
        tag = e.tag.split("}")[1]
        item = {"type": tag}
        for k in ("blurRad", "dist", "rad", "size"):
            if e.get(k):
                item[k + "_px"] = round(int(e.get(k)) * scale, 1)
        if e.get("dir"):
            item["dir_deg"] = int(e.get("dir")) / 60000
        col = _xml_color(e, ns)
        if col:
            item["color"] = col
        out.append(item)
    return out


def ingest_pptx(path: Path, out: Path):
    need("pptx", "python-pptx")
    from pptx import Presentation
    from pptx.util import Emu
    prs = Presentation(str(path))
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
          "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
    sw, sh = prs.slide_width, prs.slide_height
    scale = CANVAS_W / sw
    media_dir = out / "assets"
    media_dir.mkdir(parents=True, exist_ok=True)
    media_index = {}

    # theme fonts / colors (từ master đầu tiên)
    theme = {}
    try:
        master = prs.slide_masters[0]
        for rel in master.part.rels.values():
            if "theme" in rel.reltype:
                from lxml import etree
                tx = etree.fromstring(rel.target_part.blob)
                cs = tx.find(".//a:clrScheme", ns)
                if cs is not None:
                    theme["colors"] = {}
                    for c in cs:
                        name = c.tag.split("}")[1]
                        col = _xml_color(c, ns)
                        if col:
                            theme["colors"][name] = col.get("hex") or col
                fs = tx.find(".//a:fontScheme", ns)
                if fs is not None:
                    theme["fonts"] = {
                        "major": (fs.find("a:majorFont/a:latin", ns).get("typeface") if fs.find("a:majorFont/a:latin", ns) is not None else None),
                        "minor": (fs.find("a:minorFont/a:latin", ns).get("typeface") if fs.find("a:minorFont/a:latin", ns) is not None else None)}
    except Exception as e:  # noqa: BLE001
        theme["error"] = str(e)

    def walk(shapes, xf, depth, slide_no, acc):
        # xf: (ox, oy, sx, sy) map child EMU -> slide EMU
        for shp in shapes:
            el = shp._element
            try:
                left, top, w, h = shp.left or 0, shp.top or 0, shp.width or 0, shp.height or 0
            except Exception:  # noqa: BLE001
                left = top = w = h = 0
            X = xf[0] + left * xf[2]
            Y = xf[1] + top * xf[3]
            W = w * xf[2]
            H = h * xf[3]
            item = {
                "slide": slide_no, "depth": depth, "name": shp.name,
                "kind": str(shp.shape_type).split(".")[-1].split(" ")[0] if shp.shape_type else el.tag.split("}")[1],
                "box": [_emu_px(X, scale), _emu_px(Y, scale), _emu_px(W, scale), _emu_px(H, scale)],
                "rot": getattr(shp, "rotation", 0) or 0,
            }
            sppr = el.find("p:spPr", ns) if el.find("p:spPr", ns) is not None else el.find("p:grpSpPr", ns)
            geom = sppr.find("a:prstGeom", ns) if sppr is not None else None
            if geom is not None:
                item["geom"] = geom.get("prst")
                adj = [int(g.get("fmla", "val 0").split()[-1]) for g in geom.findall("a:avLst/a:gd", ns)]
                if adj:
                    item["adj"] = adj
                if item["geom"] == "roundRect":
                    a = adj[0] if adj else 16667
                    item["radius_px"] = round(a / 100000 * min(W, H) * scale, 1)
            elif sppr is not None and sppr.find("a:custGeom", ns) is not None:
                item["geom"] = "custom"
            fill = _fill_from_sppr(sppr, ns)
            if fill:
                item["fill"] = fill
            ln = sppr.find("a:ln", ns) if sppr is not None else None
            if ln is not None and ln.find("a:noFill", ns) is None:
                item["line"] = {"w_px": round(int(ln.get("w", 12700)) * scale, 2),
                                **(_xml_color(ln.find("a:solidFill", ns), ns) or {})}
                dash = ln.find("a:prstDash", ns)
                if dash is not None:
                    item["line"]["dash"] = dash.get("val")
            eff = _effects(sppr, ns, scale)
            if eff:
                item["effects"] = eff

            # picture
            if el.tag.endswith("}pic"):
                try:
                    blob = shp.image.blob
                    hsh = hashlib.sha1(blob).hexdigest()[:10]
                    ext = shp.image.ext
                    fn = f"img_{hsh}.{ext}"
                    if hsh not in media_index:
                        (media_dir / fn).write_bytes(blob)
                        media_index[hsh] = {"file": f"assets/{fn}", "slides": [], "px": list(shp.image.size)}
                    media_index[hsh]["slides"].append(slide_no)
                    item["image"] = f"assets/{fn}"
                    item["crop"] = [round(getattr(shp, k, 0) or 0, 3) for k in ("crop_left", "crop_top", "crop_right", "crop_bottom")]
                except Exception as e:  # noqa: BLE001
                    item["image_error"] = str(e)
                bf = el.find("p:blipFill", ns)
                if bf is not None and bf.find("a:blip/a:alphaModFix", ns) is not None:
                    item["image_alpha"] = int(bf.find("a:blip/a:alphaModFix", ns).get("amt")) / 100000

            # text
            if getattr(shp, "has_text_frame", False) and shp.has_text_frame and shp.text_frame.text.strip():
                tf = shp.text_frame
                body = el.find(".//p:txBody/a:bodyPr", ns)
                if body is not None:
                    item["inset_px"] = [round(int(body.get(k, d)) * scale, 1) for k, d in
                                        (("lIns", 91440), ("tIns", 45720), ("rIns", 91440), ("bIns", 45720))]
                    item["anchor"] = body.get("anchor", "t")
                    item["autofit"] = "norm" if body.find("a:normAutofit", ns) is not None else (
                        "shape" if body.find("a:spAutoFit", ns) is not None else "none")
                paras = []
                for p in tf.paragraphs:
                    pPr = p._p.find("a:pPr", ns)
                    para = {"text": "".join(r.text for r in p.runs), "level": p.level,
                            "align": pPr.get("algn") if pPr is not None else None, "runs": []}
                    if pPr is not None:
                        ls = pPr.find("a:lnSpc/a:spcPct", ns)
                        if ls is not None:
                            para["line_height"] = int(ls.get("val")) / 100000
                        lsp = pPr.find("a:lnSpc/a:spcPts", ns)
                        if lsp is not None:
                            para["line_height_px"] = round(int(lsp.get("val")) / 100 * 12700 * scale, 1)
                        for k in ("spcBef", "spcAft"):
                            s = pPr.find(f"a:{k}/a:spcPts", ns)
                            if s is not None:
                                para[k + "_px"] = round(int(s.get("val")) / 100 * 12700 * scale, 1)
                        if pPr.find("a:buChar", ns) is not None:
                            para["bullet"] = pPr.find("a:buChar", ns).get("char")
                        elif pPr.find("a:buAutoNum", ns) is not None:
                            para["bullet"] = "autonum"
                    for r in p.runs:
                        rPr = r._r.find("a:rPr", ns)
                        f = r.font
                        run = {"text": r.text}
                        latin = rPr.find("a:latin", ns) if rPr is not None else None
                        run["font"] = (latin.get("typeface") if latin is not None else None) or f.name
                        if f.size:
                            run["size_px"] = round(f.size * scale, 1)
                        run["bold"] = bool(f.bold) if f.bold is not None else None
                        run["italic"] = bool(f.italic) if f.italic is not None else None
                        if rPr is not None:
                            col = _xml_color(rPr.find("a:solidFill", ns), ns)
                            if col:
                                run["color"] = col
                            if rPr.get("spc"):
                                run["tracking_px"] = round(int(rPr.get("spc")) / 100 * 12700 * scale, 2)
                            if rPr.get("cap"):
                                run["cap"] = rPr.get("cap")
                            if rPr.get("u") and rPr.get("u") != "none":
                                run["underline"] = rPr.get("u")
                            if rPr.find("a:gradFill", ns) is not None:
                                run["gradient_text"] = True
                            if rPr.find("a:ln", ns) is not None:
                                run["outline_text"] = True
                        para["runs"].append(run)
                    paras.append(para)
                item["paragraphs"] = paras
            acc.append(item)

            if el.tag.endswith("}grpSp"):
                gx = el.find("p:grpSpPr/a:xfrm", ns)
                if gx is not None and gx.find("a:chExt", ns) is not None:
                    off, ext = gx.find("a:off", ns), gx.find("a:ext", ns)
                    choff, chext = gx.find("a:chOff", ns), gx.find("a:chExt", ns)
                    cx, cy = int(chext.get("cx")) or 1, int(chext.get("cy")) or 1
                    sx = int(ext.get("cx")) / cx * xf[2]
                    sy = int(ext.get("cy")) / cy * xf[3]
                    ox = xf[0] + int(off.get("x")) * xf[2] - int(choff.get("x")) * sx
                    oy = xf[1] + int(off.get("y")) * xf[3] - int(choff.get("y")) * sy
                    # python-pptx trả left/top theo hệ con → dùng transform riêng
                    walk_child(shp.shapes, (ox, oy, sx, sy), depth + 1, slide_no, acc)

    def walk_child(shapes, xf, depth, slide_no, acc):
        walk(shapes, xf, depth, slide_no, acc)

    slides = []
    for i, s in enumerate(prs.slides, 1):
        acc = []
        bg = None
        try:
            bgel = s._element.find("p:cSld/p:bg/p:bgPr", ns)
            if bgel is not None:
                bg = _fill_from_sppr(bgel, ns)
        except Exception:  # noqa: BLE001
            pass
        walk(s.shapes, (0, 0, 1, 1), 0, i, acc)
        notes = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
        slides.append({"slide": i, "layout": s.slide_layout.name, "background": bg,
                       "shapes": acc, "notes": notes})
    data = {"source": str(path), "slide_size_emu": [sw, sh],
            "aspect": round(sw / sh, 4), "scale_to_1920": scale, "theme": theme,
            "slides": slides, "media": media_index}
    save_json(data, out / "raw" / "pptx.json")
    return data


def pptx_text_spans(data):
    """Chuẩn hoá text của PPTX thành spans giống PDF để thống kê chung."""
    spans = []
    for s in data["slides"]:
        for shp in s["shapes"]:
            for p in shp.get("paragraphs", []):
                for r in p["runs"]:
                    if not r["text"].strip():
                        continue
                    fam, style = split_font(r.get("font") or "?")
                    col = (r.get("color") or {}).get("hex")
                    spans.append({"page": s["slide"], "font": fam, "style": style,
                                  "weight": style_weight(style, bool(r.get("bold"))),
                                  "size": r.get("size_px"), "color": col, "text": r["text"],
                                  "bbox": shp["box"], "tracking": r.get("tracking_px"),
                                  "cap": r.get("cap"), "line_height": p.get("line_height"),
                                  "align": p.get("align")})
    return spans


# ----------------------------------------------------------------------------- PDF ingest

def ingest_pdf(path: Path, out: Path, render=True):
    fitz = need("fitz", "pymupdf")
    doc = fitz.open(str(path))
    pages_dir = out / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    pages = []
    for pno, page in enumerate(doc, 1):
        scale = CANVAS_W / page.rect.width
        rec = {"page": pno, "size_pt": [page.rect.width, page.rect.height], "scale": scale,
               "spans": [], "drawings": [], "images": []}
        d = page.get_text("dict")
        for b in d["blocks"]:
            if b.get("type") == 1:
                continue
            for ln in b.get("lines", []):
                for sp in ln["spans"]:
                    if not sp["text"].strip():
                        continue
                    fam, style = split_font(sp["font"])
                    rec["spans"].append({
                        "font": fam, "style": style,
                        "weight": style_weight(style, bool(sp["flags"] & 16)),
                        "italic": bool(sp["flags"] & 2),
                        "size": round(sp["size"] * scale, 1),
                        "color": "#%06X" % sp["color"],
                        "text": sp["text"],
                        "bbox": [round(v * scale, 1) for v in sp["bbox"]],
                        "dir": [round(v, 2) for v in ln.get("dir", (1, 0))],
                    })
        for dr in page.get_drawings():
            r = dr.get("rect")
            if r is None:
                continue
            item = {"bbox": [round(v * scale, 1) for v in (r.x0, r.y0, r.x1, r.y1)],
                    "type": dr.get("type"),
                    "n_curves": sum(1 for it in dr.get("items", []) if it[0] == "c"),
                    "n_items": len(dr.get("items", []))}
            if dr.get("fill") is not None:
                item["fill"] = hexify([v * 255 for v in dr["fill"]])
                item["fill_opacity"] = dr.get("fill_opacity")
            if dr.get("color") is not None:
                item["stroke"] = hexify([v * 255 for v in dr["color"]])
                item["stroke_w"] = round((dr.get("width") or 0) * scale, 2)
            rec["drawings"].append(item)
        for info in page.get_image_info(xrefs=True):
            bb = info.get("bbox")
            rec["images"].append({"bbox": [round(v * scale, 1) for v in bb],
                                  "px": [info.get("width"), info.get("height")],
                                  "xref": info.get("xref")})
        if render:
            pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
            pix.save(str(pages_dir / f"p{pno:02d}.png"))
        pages.append(rec)
    data = {"source": str(path), "n_pages": len(pages), "pages": pages}
    save_json(data, out / "raw" / "pdf.json")
    return data


def pptx_to_pdf(path: Path, workdir: Path):
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        return None
    subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", str(workdir), str(path)],
                   check=False, capture_output=True, timeout=240)
    pdf = workdir / (path.stem + ".pdf")
    return pdf if pdf.exists() else None


# ----------------------------------------------------------------------------- summary

def summarize(spans, shapes_by_page, pixel, pages_meta):
    """spans: list(dict page,font,weight,size,color,text,bbox). Trả về dict thống kê."""
    s = {}
    chars = lambda t: len(t.strip())  # noqa: E731
    fam = Counter()
    fam_w = defaultdict(Counter)
    for sp in spans:
        fam[sp["font"]] += chars(sp["text"])
        fam_w[sp["font"]][sp.get("weight", 400)] += chars(sp["text"])
    s["fonts"] = [{"family": f, "chars": c, "weights": dict(fam_w[f])} for f, c in fam.most_common()]

    # thang chữ: cụm theo (font, weight, size≈)
    combos = defaultdict(lambda: {"chars": 0, "pages": set(), "colors": Counter(), "examples": [],
                                  "tracking": Counter(), "cap": Counter(), "lh": Counter()})
    for sp in spans:
        if not sp.get("size"):
            continue
        key = (sp["font"], sp.get("weight", 400), round(sp["size"]))
        c = combos[key]
        c["chars"] += chars(sp["text"])
        c["pages"].add(sp["page"])
        if sp.get("color"):
            c["colors"][sp["color"]] += chars(sp["text"])
        if len(c["examples"]) < 3 and len(sp["text"].strip()) > 2:
            c["examples"].append(sp["text"].strip()[:60])
        if sp.get("tracking") is not None:
            c["tracking"][sp["tracking"]] += 1
        if sp.get("cap"):
            c["cap"][sp["cap"]] += 1
        if sp.get("line_height"):
            c["lh"][sp["line_height"]] += 1
        if sp["text"].strip() and sp["text"].strip() == sp["text"].strip().upper() and any(ch.isalpha() for ch in sp["text"]):
            c["cap"]["upper(text)"] += 1
    scale_rows = []
    for (f, w, sz), c in sorted(combos.items(), key=lambda kv: -kv[0][2]):
        scale_rows.append({"font": f, "weight": w, "size_px": sz, "chars": c["chars"],
                           "pages": sorted(c["pages"]), "colors": [k for k, _ in c["colors"].most_common(3)],
                           "examples": c["examples"],
                           "tracking_px": [k for k, _ in c["tracking"].most_common(2)],
                           "case": [k for k, _ in c["cap"].most_common(2)],
                           "line_height": [k for k, _ in c["lh"].most_common(2)]})
    s["type_scale"] = scale_rows
    sizes = sorted({r["size_px"] for r in scale_rows}, reverse=True)
    if len(sizes) >= 2:
        ratios = [round(a / b, 3) for a, b in zip(sizes, sizes[1:]) if b]
        s["size_ratios"] = ratios

    # màu chữ
    tc = Counter()
    for sp in spans:
        if sp.get("color"):
            tc[sp["color"]] += chars(sp["text"])
    s["text_colors"] = [{"hex": h, "chars": n} for h, n in tc.most_common(12)]

    # màu khối (diện tích) + bo góc + nét + hiệu ứng
    fc = Counter()
    radii, strokes, effects, geoms = Counter(), Counter(), Counter(), Counter()
    for pg, shapes in shapes_by_page.items():
        for shp in shapes:
            box = shp.get("box") or shp.get("bbox")
            if not box:
                continue
            if "fill" in shp and isinstance(shp["fill"], dict) and shp["fill"].get("hex"):
                area = (box[2] * box[3]) if "box" in shp else max(0, (box[2] - box[0]) * (box[3] - box[1]))
                fc[shp["fill"]["hex"]] += area
            elif isinstance(shp.get("fill"), str):
                b = shp["bbox"]
                fc[shp["fill"]] += max(0, (b[2] - b[0]) * (b[3] - b[1]))
            if shp.get("radius_px") is not None:
                radii[round(shp["radius_px"])] += 1
            if shp.get("line"):
                strokes[shp["line"].get("w_px")] += 1
            if shp.get("stroke_w"):
                strokes[shp["stroke_w"]] += 1
            for e in shp.get("effects") or []:
                effects[json.dumps({k: v for k, v in e.items() if k != "color"}, sort_keys=True)] += 1
            if shp.get("geom"):
                geoms[shp["geom"]] += 1
    tot = sum(fc.values()) or 1
    s["fill_colors"] = [{"hex": h, "area_pct": round(100 * a / (tot), 1)} for h, a in fc.most_common(12)]
    s["radii_px"] = dict(radii.most_common(8))
    s["stroke_px"] = {str(k): v for k, v in strokes.most_common(8)}
    s["effects"] = dict(effects.most_common(8))
    s["geometries"] = dict(geoms.most_common(12))

    # lưới: mép trái / phải / trên của khối chữ
    lefts, rights, tops = [], [], []
    for sp in spans:
        b = sp["bbox"]
        if len(b) == 4 and sp.get("_xyxy", True):
            x0, y0, x1 = b[0], b[1], b[2]
            if "box" in sp:  # không xảy ra, giữ cho rõ
                pass
            lefts.append((x0, 1))
            rights.append((x1, 1))
            tops.append((y0, 1))
    s["left_edges"] = [round(v) for v, _ in cluster_values(lefts, 6)[:8]]
    s["right_edges"] = [round(v) for v, _ in cluster_values(rights, 6)[:6]]
    if lefts:
        s["safe_area_guess"] = {"left": round(min(v for v, _ in lefts)),
                                "right": round(CANVAS_W - max(v for v, _ in rights)),
                                "top": round(min(v for v, _ in tops)),
                                "bottom": round(CANVAS_H - max(sp["bbox"][3] for sp in spans))}

    # nhịp dọc: khoảng cách giữa các khối chữ cùng cột liền nhau
    gaps = Counter()
    by_page = defaultdict(list)
    for sp in spans:
        by_page[sp["page"]].append(sp["bbox"])
    for pg, boxes in by_page.items():
        boxes = sorted(boxes, key=lambda b: (round(b[0] / 8), b[1]))
        for a, b in zip(boxes, boxes[1:]):
            if abs(a[0] - b[0]) <= 8 and b[1] > a[3]:
                g = round((b[1] - a[3]) / 4) * 4
                if 0 < g < 300:
                    gaps[g] += 1
    s["vertical_gaps_px"] = dict(gaps.most_common(10))

    s["pixel_palette_global"] = pixel.get("global", [])
    s["pages"] = pages_meta
    return s


def summary_md(s, out_md: Path, sources):
    L = ["# Ingest summary", "", "Nguồn: " + ", ".join(map(str, sources)), "",
         "Mọi số đo quy về canvas 1920×1080 px. Đây là **bằng chứng đo được**, chưa phải spec: "
         "khi viết tokens phải đối chiếu với ảnh trang.", ""]
    L += ["## Font (theo số ký tự)", "| Family | Ký tự | Weights |", "|---|---|---|"]
    for f in s["fonts"][:10]:
        L.append(f"| {f['family']} | {f['chars']} | {', '.join(f'{k}:{v}' for k, v in sorted(f['weights'].items()))} |")
    L += ["", "## Thang chữ ứng viên (font · weight · size px)",
          "| Size | Font | W | Ký tự | Trang | Màu | Case | Tracking | LH | Ví dụ |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in s["type_scale"][:30]:
        pg = r["pages"]
        pg_s = ",".join(map(str, pg[:8])) + ("…" if len(pg) > 8 else "")
        L.append(f"| {r['size_px']} | {r['font']} | {r['weight']} | {r['chars']} | {pg_s} | {' '.join(r['colors'])} | "
                 f"{' '.join(map(str, r['case']))} | {' '.join(map(str, r['tracking_px']))} | "
                 f"{' '.join(map(str, r['line_height']))} | {' / '.join(r['examples'])[:70]} |")
    if s.get("size_ratios"):
        L += ["", f"Tỉ lệ giữa các bậc size liền kề: {s['size_ratios']}"]
    L += ["", "## Màu chữ", ", ".join(f"{c['hex']} ({c['chars']})" for c in s["text_colors"])]
    L += ["", "## Màu khối (theo diện tích)", ", ".join(f"{c['hex']} {c['area_pct']}%" for c in s["fill_colors"])]
    L += ["", "## Bảng màu pixel toàn bộ trang", ", ".join(f"{c['hex']} {c['pct']}%" for c in s["pixel_palette_global"])]
    L += ["", "## Hình khối", f"- Bo góc px: {s['radii_px']}", f"- Nét px: {s['stroke_px']}",
          f"- Hình dạng: {s['geometries']}", f"- Hiệu ứng: {s['effects']}"]
    L += ["", "## Lưới & khoảng cách", f"- Mép trái phổ biến: {s.get('left_edges')}",
          f"- Mép phải phổ biến: {s.get('right_edges')}", f"- Vùng an toàn ước lượng: {s.get('safe_area_guess')}",
          f"- Khoảng cách dọc giữa khối chữ: {s.get('vertical_gaps_px')}"]
    L += ["", "## Từng trang", "| Trang | Nền (mép) | Khối chữ | Từ | Ảnh | Hình | Top màu pixel |", "|---|---|---|---|---|---|---|"]
    for p in s["pages"]:
        L.append(f"| p{p['page']:02d} | {p.get('edge_bg')} | {p.get('n_text')} | {p.get('words')} | {p.get('n_images')} | "
                 f"{p.get('n_shapes')} | {' '.join(c['hex'] + ' ' + str(c['pct']) + '%' for c in p.get('palette', [])[:4])} |")
    out_md.write_text("\n".join(L) + "\n", encoding="utf-8")


def cmd_ingest(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "pages").mkdir(exist_ok=True)
    sources = []
    for s in a.sources:
        p = Path(s)
        if p.is_dir():
            sources += sorted(q for q in p.iterdir() if q.suffix.lower() in IMG_EXT | {".pdf", ".pptx"})
        else:
            sources.append(p)
    pptx_srcs = [p for p in sources if p.suffix.lower() == ".pptx"]
    pdf_srcs = [p for p in sources if p.suffix.lower() == ".pdf"]
    img_srcs = [p for p in sources if p.suffix.lower() in IMG_EXT]

    spans, shapes_by_page, pages_meta = [], defaultdict(list), {}
    pptx_data = pdf_data = None
    if pptx_srcs:
        pptx_data = ingest_pptx(pptx_srcs[0], out)
        spans = pptx_text_spans(pptx_data)
        # PPTX spans dùng box [x,y,w,h] → đổi sang xyxy cho thống kê lưới
        for sp in spans:
            x, y, w, h = sp["bbox"]
            sp["bbox"] = [x, y, x + w, y + h]
        for s in pptx_data["slides"]:
            shapes_by_page[s["slide"]] = s["shapes"]
        if not pdf_srcs and not img_srcs:
            tmp = Path(tempfile.mkdtemp())
            pdf = pptx_to_pdf(pptx_srcs[0], tmp)
            if pdf:
                pdf_srcs = [pdf]
                print("[ingest] Render PPTX qua LibreOffice (font có thể bị thay nếu máy thiếu font; "
                      "ảnh xuất PNG/PDF từ Canva luôn chính xác hơn).")
    if pdf_srcs:
        pdf_data = ingest_pdf(pdf_srcs[0], out, render=True)
        if not pptx_data:
            for pg in pdf_data["pages"]:
                for sp in pg["spans"]:
                    sp["page"] = pg["page"]
                    spans.append(sp)
                shapes_by_page[pg["page"]] = pg["drawings"]
    if img_srcs and pdf_data and len(img_srcs) != pdf_data["n_pages"]:
        print(f"[ingest] Có {len(img_srcs)} ảnh PNG nhưng PDF có {pdf_data['n_pages']} trang: giữ ảnh render từ PDF, bỏ qua PNG.")
        img_srcs = []
    if img_srcs:
        from PIL import Image
        for i, p in enumerate(img_srcs, 1):
            im = Image.open(p).convert("RGB")
            r = CANVAS_W / im.width
            im.resize((CANVAS_W, round(im.height * r)), Image.LANCZOS).save(out / "pages" / f"p{i:02d}.png")

    pngs = sorted((out / "pages").glob("p*.png"))
    pixel = {"pages": {}}
    glob = Counter()
    for png in pngs:
        pal = pixel_palette(png)
        n = int(png.stem[1:])
        pixel["pages"][n] = pal
        for c in pal["colors"]:
            glob[c["hex"]] += c["pct"]
    tot = sum(glob.values()) or 1
    merged = []
    for h, v in glob.most_common():
        rgb = hex_to_rgb(h)
        for m in merged:
            if color_dist(rgb, hex_to_rgb(m["hex"])) < 18:
                m["pct"] += v
                break
        else:
            merged.append({"hex": h, "pct": v})
    pixel["global"] = [{"hex": m["hex"], "pct": round(100 * m["pct"] / tot, 1)} for m in
                       sorted(merged, key=lambda m: -m["pct"])[:14]]

    n_pages = max([len(pngs)] + [s["page"] for s in spans] if spans else [len(pngs)])
    meta = []
    for n in range(1, n_pages + 1):
        ps = [sp for sp in spans if sp["page"] == n]
        img_count = 0
        if pptx_data and n <= len(pptx_data["slides"]):
            img_count = sum(1 for x in pptx_data["slides"][n - 1]["shapes"] if x.get("image"))
        elif pdf_data and n <= len(pdf_data["pages"]):
            img_count = len(pdf_data["pages"][n - 1]["images"])
        pp = pixel["pages"].get(n, {})
        meta.append({"page": n, "n_text": len(ps), "words": sum(len(sp["text"].split()) for sp in ps),
                     "n_images": img_count, "n_shapes": len(shapes_by_page.get(n, [])),
                     "edge_bg": pp.get("edge_bg"), "palette": pp.get("colors", [])[:6]})
    summ = summarize(spans, shapes_by_page, pixel, meta)
    save_json(summ, out / "summary.json")
    save_json(pixel, out / "raw" / "pixel_palette.json")
    summary_md(summ, out / "summary.md", sources)
    if pngs:
        contact_sheet(pngs, out / "contact-sheet.png", title="Reference pages")
    print(f"[ingest] {len(pngs)} trang → {out}/pages ; đọc {out}/summary.md trước, rồi xem contact-sheet.png")
    if not pptx_data and not pdf_data:
        print("[ingest] CHỈ có ảnh: font/size phải suy từ mắt nhìn. Xin thêm bản PDF hoặc PPTX để đo chính xác.")


# ----------------------------------------------------------------------------- specimen

SPECIMEN_TEXT = "Thiết kế chỉn chu, ấn tượng từng chi tiết"


def cmd_specimen(a):
    t = json.loads(Path(a.tokens).read_text(encoding="utf-8"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    colors = t.get("colors", {})
    fonts = t.get("fonts", {})
    typ = t.get("type", {})
    links = [f.get("import") for f in fonts.values() if f.get("import")]

    def fam(role):
        f = fonts.get(role, {})
        return f"'{f.get('family', role)}', {f.get('fallback', 'sans-serif')}"

    sw = "".join(
        f"<div class=sw><i style='background:{v['value'] if isinstance(v, dict) else v}'></i>"
        f"<b>{k}</b><span>{(v['value'] if isinstance(v, dict) else v)}</span>"
        f"<em>{v.get('role', '') if isinstance(v, dict) else ''}</em></div>" for k, v in colors.items())
    rows = ""
    for k, v in typ.items():
        col = colors.get(v.get("color", ""), {})
        colv = col.get("value") if isinstance(col, dict) else (col or "#111")
        size = v.get("size", 32)
        show = min(size, 140)
        style = (f"font-family:{fam(v.get('font', 'body'))};font-size:{show}px;font-weight:{v.get('weight', 400)};"
                 f"line-height:{v.get('lineHeight', 1.2)};letter-spacing:{v.get('tracking', 0)}em;"
                 f"text-transform:{v.get('case', 'none')};color:{colv};font-style:{v.get('style', 'normal')}")
        rows += (f"<div class=tr><div class=meta><b>{k}</b><br>{fonts.get(v.get('font', ''), {}).get('family', v.get('font'))} "
                 f"{v.get('weight', 400)} · {size}px · lh {v.get('lineHeight', '')} · tr {v.get('tracking', 0)}em"
                 f"{' (preview thu nhỏ)' if show != size else ''}</div><div style=\"{style}\">{v.get('sample') or SPECIMEN_TEXT}</div></div>")
    space = t.get("space", {})
    sp = "".join(f"<div class=spc><i style='width:{v}px'></i>{v}</div>" for v in space.get("scale", []))
    rad = "".join(f"<div class=rad style='border-radius:{v}px'>{k}<br>{v}px</div>" for k, v in t.get("radius", {}).items())
    sh = "".join(f"<div class=rad style='box-shadow:{v};border-radius:16px'>{k}</div>" for k, v in t.get("shadow", {}).items())
    bg = colors.get("bg", {})
    bgv = bg.get("value") if isinstance(bg, dict) else (bg or "#fff")
    html = f"""<!DOCTYPE html><html lang=vi><head><meta charset=utf-8>
{''.join(f'<link rel=stylesheet href="{l}">' for l in links)}
<style>body{{margin:0;background:#EDEDED;font:14px/1.4 system-ui,sans-serif;color:#222}}
.board{{width:1920px;padding:56px;box-sizing:border-box}}h1{{font-size:28px;margin:0 0 8px}}h2{{font-size:18px;margin:40px 0 16px;
text-transform:uppercase;letter-spacing:.1em;color:#666}}.sws{{display:flex;flex-wrap:wrap;gap:16px}}
.sw{{width:200px;background:#fff;border-radius:12px;padding:12px;box-sizing:border-box}}.sw i{{display:block;height:90px;border-radius:8px;
border:1px solid #0001;margin-bottom:8px}}.sw span,.sw em{{display:block;color:#666;font-size:12px}}
.tr{{background:{bgv};padding:20px 28px;border-radius:12px;margin-bottom:10px;overflow:hidden}}.tr .meta{{font:12px/1.4 monospace;color:#888;margin-bottom:6px}}
.spc{{display:flex;align-items:center;gap:12px;margin:6px 0}}.spc i{{height:16px;background:#E4572E;display:block}}
.rads{{display:flex;gap:24px;flex-wrap:wrap}}.rad{{width:160px;height:110px;background:#fff;border:2px solid #333;display:flex;align-items:center;
justify-content:center;text-align:center}}</style></head><body><div class=board>
<h1>{t.get('meta', {}).get('name', 'Style spec')}</h1><div>{' · '.join(t.get('meta', {}).get('style_keywords', []))}</div>
<h2>Colors</h2><div class=sws>{sw}</div><h2>Typography</h2>{rows}<h2>Spacing</h2>{sp}
<h2>Radius & Shadow</h2><div class=rads>{rad}{sh}</div></div></body></html>"""
    (out / "specimen.html").write_text(html, encoding="utf-8")
    try:
        with _browser() as (page, _):
            page.set_viewport_size({"width": 1920, "height": 1080})
            page.goto((out / "specimen.html").resolve().as_uri())
            page.wait_for_timeout(1200)
            page.screenshot(path=str(out / "specimen.png"), full_page=True)
        print(f"[specimen] {out}/specimen.html + specimen.png")
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print(f"[specimen] Đã ghi HTML; chụp ảnh lỗi: {e}")


# ----------------------------------------------------------------------------- browser

class _browser:
    def __enter__(self):
        need("playwright")
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        exe = os.environ.get("DECKKIT_CHROME") or next(
            (p for p in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
                         "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") if Path(p).exists()), None)
        try:
            self.b = self.pw.chromium.launch(**({"executable_path": exe} if exe else {}))
        except Exception as e:  # noqa: BLE001
            self.pw.stop()
            sys.exit(f"[deckkit] Không mở được Chromium ({e}). Chạy: python -m playwright install chromium "
                     "hoặc đặt DECKKIT_CHROME=<đường dẫn Chrome>.")
        self.ctx = self.b.new_context(viewport={"width": CANVAS_W, "height": CANVAS_H}, device_scale_factor=1)
        self.page = self.ctx.new_page()
        self.console = []
        self.page.on("console", lambda m: self.console.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        self.page.on("pageerror", lambda e: self.console.append(f"pageerror: {e}"))
        return self.page, self.console

    def __exit__(self, *exc):
        self.b.close()
        self.pw.stop()


# ----------------------------------------------------------------------------- QA

QA_JS = r"""
(cfg) => {
  const toHex = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); if (p.length > 3 && p[3] === 0) return null;
    return '#' + p.slice(0,3).map(v => Math.round(v).toString(16).padStart(2,'0')).join('').toUpperCase(); };
  const alphaOf = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return 1; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return p.length > 3 ? p[3] : 1; };
  const rgb = (h) => [1,3,5].map(i => parseInt(h.slice(i,i+2),16));
  const lum = (h) => { const [r,g,b] = rgb(h).map(v => { v/=255; return v <= 0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*r+0.7152*g+0.0722*b; };
  const ratio = (a,b) => { const x = lum(a), y = lum(b); return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05); };
  const near = (h, list, tol) => list.some(l => { const a = rgb(h), b = rgb(l); return Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]) <= tol; });
  const inter = (a,b) => { const x = Math.max(0, Math.min(a.right,b.right) - Math.max(a.left,b.left)); const y = Math.max(0, Math.min(a.bottom,b.bottom) - Math.max(a.top,b.top)); return x*y; };
  const slides = [...document.querySelectorAll(cfg.slideSel)];
  const res = [];
  slides.forEach((slide, si) => {
    slide.scrollIntoView({block: 'start'});
    const S = slide.getBoundingClientRect();
    const issues = [];
    const add = (sev, code, msg, el) => issues.push({sev, code, msg, el: el ? (el.className && el.className.baseVal === undefined ? (el.tagName.toLowerCase() + (el.className ? '.' + String(el.className).trim().split(/\s+/).join('.') : '')) : el.tagName.toLowerCase()) + (el && el.textContent ? ' «' + el.textContent.trim().slice(0,40) + '»' : '') : ''});
    // text leaves
    const leaves = [];
    const walker = document.createTreeWalker(slide, NodeFilter.SHOW_TEXT);
    const seen = new Set();
    while (walker.nextNode()) {
      const n = walker.currentNode; if (!n.textContent.trim()) continue;
      const el = n.parentElement; if (seen.has(el)) continue;
      const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) === 0) continue;
      if (el.closest('[data-qa-ignore]')) continue;
      seen.add(el);
      const r = document.createRange(); r.selectNodeContents(el);
      const rects = [...r.getClientRects()].filter(x => x.width > 0 && x.height > 0);
      if (!rects.length) continue;
      const u = rects.reduce((a,b) => ({left:Math.min(a.left,b.left),top:Math.min(a.top,b.top),right:Math.max(a.right,b.right),bottom:Math.max(a.bottom,b.bottom)}), {left:1e9,top:1e9,right:-1e9,bottom:-1e9});
      // hộp dòng (line box): với khối block, kẹp vùng chữ theo khung phần tử để line-height nhỏ không bị tính là chồng
      const E = el.getBoundingClientRect();
      const lb = (cs.display !== 'inline') ? {left:Math.max(u.left,E.left), top:Math.max(u.top,E.top), right:Math.min(u.right,E.right), bottom:Math.min(u.bottom,E.bottom)} : u;
      leaves.push({el, u, lb, cs});
    }
    let words = 0; const fontsUsed = new Set(); const colorsUsed = new Set(); const sizes = new Set();
    leaves.forEach(({el,u,cs}) => {
      words += el.textContent.trim().split(/\s+/).filter(Boolean).length;
      if (/\S\s[·•|]\s\S/.test(el.textContent) && !el.closest('[data-qa-allow-sep]')) add('warn','SEPARATOR_JOIN','ghép nhiều ý bằng · • | trên một dòng', el);
      const fs = parseFloat(cs.fontSize); sizes.add(Math.round(fs));
      const fam = cs.fontFamily.split(',')[0].replace(/["']/g,'').trim(); fontsUsed.add(fam);
      if (cfg.fonts.length && !cfg.fonts.includes(fam.toLowerCase())) add('error','FONT_OFF_TOKEN',`font "${fam}" không có trong tokens`, el);
      if (fs < cfg.minFont && !el.closest('[data-chrome]')) add('error','FONT_TOO_SMALL',`${fs}px < ${cfg.minFont}px`, el);
      // ra ngoài slide / vùng an toàn
      if (u.left < S.left-1 || u.top < S.top-1 || u.right > S.right+1 || u.bottom > S.bottom+1) add('error','OUT_OF_SLIDE','chữ vượt khỏi slide', el);
      else if (!el.closest('[data-bleed],[data-chrome]') && (u.left < S.left+cfg.safe.left-2 || u.right > S.right-cfg.safe.right+2 || u.top < S.top+cfg.safe.top-2 || u.bottom > S.bottom-cfg.safe.bottom+2)) add('warn','OUTSIDE_SAFE_AREA','chữ nằm ngoài vùng an toàn', el);
      // tràn khung chứa: tổ tiên gần nhất có nền / viền / overflow / data-box
      let p = el; let box = null;
      while (p && p !== slide) { const c = getComputedStyle(p);
        if (p !== el && (p.hasAttribute('data-box') || (c.backgroundColor && toHex(c.backgroundColor)) || c.backgroundImage !== 'none' || parseFloat(c.borderTopWidth) > 0 || c.overflow !== 'visible')) { box = p; break; }
        p = p.parentElement; }
      if (box) { const B = box.getBoundingClientRect(); if (u.left < B.left-1 || u.right > B.right+1 || u.top < B.top-1 || u.bottom > B.bottom+1) add('error','TEXT_OVERFLOW_BOX','chữ tràn khỏi khung chứa', el); }
      if (el.scrollWidth > el.clientWidth + 2 && cs.overflow !== 'visible') add('error','CLIPPED','chữ bị cắt (overflow hidden)', el);
      // màu
      const tc = toHex(cs.color); if (tc) { colorsUsed.add(tc);
        if (cfg.colors.length && !near(tc, cfg.colors, cfg.colorTol)) add('error','COLOR_OFF_TOKEN',`màu chữ ${tc} không thuộc tokens`, el);
        // contrast với nền hiệu lực
        // nền thật dưới chữ: lấy các phần tử chồng tại tâm khối chữ (bắt cả khối màu anh em nằm dưới chữ)
        let bg = null, complex = false;
        const cx = (u.left + u.right) / 2, cy = (u.top + u.bottom) / 2;
        const stack = (cx >= 0 && cy >= 0 && cx <= innerWidth && cy <= innerHeight) ? document.elementsFromPoint(cx, cy) : [];
        const chain = stack.length ? stack : (() => { const a = []; let q = el; while (q) { a.push(q); q = q.parentElement; } return a; })();
        for (const q of chain) { if (q !== el && el.contains(q)) continue;
          const c = getComputedStyle(q); if (c.backgroundImage !== 'none' || q.tagName === 'IMG' || q.tagName === 'VIDEO' || q.tagName === 'CANVAS' || q instanceof SVGElement) { complex = true; break; }
          const h = toHex(c.backgroundColor); if (h && alphaOf(c.backgroundColor) > 0.85) { bg = h; break; } }
        if (bg && !complex) { const cr = ratio(tc, bg); const large = fs >= cfg.largePx || (fs >= cfg.largePx*0.75 && parseInt(cs.fontWeight) >= 700);
          if (cr < (large ? 3 : 4.5)) { if (el.closest('[data-contrast-ok]')) add('info','CONTRAST_ACCEPTED',`${tc} trên ${bg} = ${cr.toFixed(2)}:1 (đã kiểm bằng mắt)`, el);
            else add('error','LOW_CONTRAST',`${tc} trên ${bg} = ${cr.toFixed(2)}:1`, el); } }
        else if (complex && !el.closest('[data-contrast-ok]')) add('info','CONTRAST_MANUAL','chữ trên ảnh/gradient: kiểm bằng mắt', el);
      }
      // dòng mồ côi: đoạn ≥2 dòng mà dòng cuối chỉ 1 từ
      if (cs.display === 'block' && el.textContent.trim().split(/\s+/).length > 4) {
        const lines = [...document.createRange().getClientRects ? (()=>{const rr=document.createRange(); rr.selectNodeContents(el); return rr.getClientRects();})() : []];
        const tops = [...new Set(lines.map(l => Math.round(l.top)))];
        if (tops.length >= 2) { const last = lines.filter(l => Math.round(l.top) === tops[tops.length-1]); const w = last.reduce((a,b)=>a+b.width,0);
          if (w < fs * 2.2 && !el.closest('[data-qa-allow-widow]')) add('warn','WIDOW','dòng cuối chỉ còn 1 từ ngắn', el); }
      }
    });
    // chồng lấn chữ-chữ
    for (let i = 0; i < leaves.length; i++) for (let j = i+1; j < leaves.length; j++) {
      const A = leaves[i], B = leaves[j]; if (A.el.contains(B.el) || B.el.contains(A.el)) continue;
      if (A.el.closest('[data-allow-overlap]') || B.el.closest('[data-allow-overlap]')) continue;
      const o = inter(A.lb, B.lb); if (o > 16) add('error','TEXT_OVERLAP', `chồng với «${B.el.textContent.trim().slice(0,30)}»`, A.el);
    }
    // màu nền/viền ngoài token + ảnh
    slide.querySelectorAll('*').forEach(el => { const c = getComputedStyle(el);
      for (const prop of ['backgroundColor','borderTopColor','borderLeftColor']) { if (prop !== 'backgroundColor' && parseFloat(c[prop.replace('Color','Width')]) === 0) continue;
        const h = toHex(c[prop]); if (h) { colorsUsed.add(h); if (cfg.colors.length && !near(h, cfg.colors, cfg.colorTol) && !el.closest('[data-qa-ignore]')) add('error','COLOR_OFF_TOKEN',`${prop} ${h} không thuộc tokens`, el); } }
      if (el.tagName === 'IMG') { const r = el.getBoundingClientRect();
        if (!el.complete || el.naturalWidth === 0) add('error','IMG_BROKEN','ảnh không tải được', el);
        else if (el.naturalWidth < r.width * 0.75) add('warn','IMG_UPSCALED',`ảnh ${el.naturalWidth}px bị phóng lên ${Math.round(r.width)}px`, el); }
      if (c.boxShadow !== 'none' && /0px 0px/.test(c.boxShadow) && !el.closest('[data-qa-ignore]')) add('info','GLOW_SHADOW','bóng không lệch (glow) — đúng với mẫu không?', el);
    });
    const textBlocks = leaves.length;
    const lang = (slide.closest('[lang]')?.getAttribute('lang') || '').toLowerCase();
    const wf = (cfg.wordFactor || {})[lang.split('-')[0]] || 1;
    const maxW = Math.round(cfg.maxWords * wf);
    if (cfg.maxWords && words > maxW) add('warn','TOO_DENSE',`${words} ${wf !== 1 ? 'âm tiết' : 'từ'} > ${maxW}` + (wf !== 1 ? ` (ngưỡng ×${wf} cho lang=${lang})` : ''), null);
    if (sizes.size > cfg.maxSizes) add('warn','TOO_MANY_SIZES',`${sizes.size} cỡ chữ trên 1 slide: ${[...sizes].sort((a,b)=>b-a).join(',')}`, null);
    res.push({index: si+1, id: slide.id || null, layout: slide.dataset.layout || null, ref: slide.dataset.ref || null,
              words, textBlocks, fonts:[...fontsUsed], sizes:[...sizes].sort((a,b)=>b-a), issues});
  });
  return res;
}
"""


def load_qa_cfg(tokens_path):
    t = json.loads(Path(tokens_path).read_text(encoding="utf-8")) if tokens_path else {}
    colors = []
    for v in t.get("colors", {}).values():
        val = v.get("value") if isinstance(v, dict) else v
        if isinstance(val, str) and val.startswith("#"):
            colors.append(val.upper()[:7])
    qa = t.get("qa", {})
    colors += [c.upper() for c in qa.get("allowColors", [])]
    fonts = [f.get("family", "").lower() for f in t.get("fonts", {}).values() if f.get("family")]
    fonts += [f.lower() for f in qa.get("allowFonts", [])]
    safe = (t.get("space", {}) or {}).get("safe", {"top": 48, "right": 64, "bottom": 48, "left": 64})
    mode = t.get("meta", {}).get("mode", "speaker")
    return {"slideSel": qa.get("slideSelector", ".slide"), "colors": colors, "fonts": fonts,
            "colorTol": qa.get("colorTolerance", 6), "minFont": qa.get("minFontPx", 20),
            "largePx": qa.get("largeTextPx", 40), "maxSizes": qa.get("maxSizesPerSlide", 5),
            "maxWords": qa.get("maxWordsPerSlide", 45 if mode == "speaker" else 110), "safe": safe,
            "maxSameLayoutRun": qa.get("maxSameLayoutRun", 2), "maxLayoutShare": qa.get("maxLayoutShare", 0.3),
            # tiếng Việt viết tách âm tiết: cùng một ý tốn ~1,6 lần số "từ" so với tiếng Anh
            "wordFactor": {"vi": 1.6, **qa.get("wordFactor", {})}}


def _prepare_static(page):
    """Hiện toàn bộ slide xếp dọc để đo (deck-template hỗ trợ class qa-mode)."""
    page.evaluate("""() => { document.documentElement.classList.add('qa-mode');
      const st = document.querySelector('.deck-stage'); if (st) st.style.transform = 'none'; }""")
    page.wait_for_timeout(300)


def cmd_qa(a):
    cfg = load_qa_cfg(a.tokens)
    out = Path(a.out)
    (out / "slides").mkdir(parents=True, exist_ok=True)
    with _browser() as (page, console):
        page.goto(Path(a.deck).resolve().as_uri())
        page.wait_for_load_state("networkidle")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(800)
        _prepare_static(page)
        fonts_status = page.evaluate("""() => [...document.fonts].map(f => ({family: f.family.replace(/["']/g,''), weight: f.weight, status: f.status}))""")
        res = page.evaluate(QA_JS, cfg)
        shots = []
        for i, el in enumerate(page.query_selector_all(cfg["slideSel"]), 1):
            p = out / "slides" / f"s{i:02d}.png"
            el.screenshot(path=str(p))
            shots.append(p)
    # cấp deck: lặp layout
    deck_issues = []
    layouts = [r["layout"] for r in res]
    if any(l is None for l in layouts):
        deck_issues.append({"sev": "warn", "code": "NO_LAYOUT_ATTR", "msg": "slide thiếu data-layout → không kiểm được nhịp bố cục"})
    run = 1
    for i in range(1, len(layouts)):
        run = run + 1 if layouts[i] and layouts[i] == layouts[i - 1] else 1
        if run > cfg["maxSameLayoutRun"]:
            deck_issues.append({"sev": "error", "code": "LAYOUT_REPEAT",
                                "msg": f"slide {i - run + 2}–{i + 1} dùng cùng layout '{layouts[i]}' {run} lần liên tiếp"})
    content = [l for l in layouts if l and not re.match(r"^(cover|closing|end|section|divider|agenda)", l)]
    if content:
        for l, n in Counter(content).items():
            if n / len(content) > cfg["maxLayoutShare"] and n > 2:
                deck_issues.append({"sev": "warn", "code": "LAYOUT_OVERUSED",
                                    "msg": f"layout '{l}' chiếm {n}/{len(content)} slide nội dung"})
        deck_issues.append({"sev": "info", "code": "LAYOUT_VARIETY",
                            "msg": f"{len(set(content))} layout khác nhau / {len(content)} slide nội dung"})
    used = {f for r in res for f in r["fonts"]}
    loaded = {f["family"] for f in fonts_status if f["status"] == "loaded"}
    declared = {f["family"] for f in fonts_status}
    generic = {"serif", "sans-serif", "monospace", "system-ui", "cursive"}
    bad = sorted(f for f in used if f not in loaded and f.lower() not in generic)
    if bad:
        deck_issues.append({"sev": "error", "code": "FONT_NOT_LOADED",
                            "msg": "font không tải được, đang hiển thị bằng font dự phòng: " + ", ".join(bad)
                                   + ("" if all(b in declared for b in bad) else " (chưa khai báo @font-face/link)")})
    for c in console:
        deck_issues.append({"sev": "warn", "code": "CONSOLE", "msg": c[:200]})

    report = {"deck": a.deck, "config": cfg, "deck_issues": deck_issues, "slides": res}
    save_json(report, out / "report.json")
    n_err = sum(1 for r in res for i in r["issues"] if i["sev"] == "error") + sum(1 for i in deck_issues if i["sev"] == "error")
    n_warn = sum(1 for r in res for i in r["issues"] if i["sev"] == "warn") + sum(1 for i in deck_issues if i["sev"] == "warn")
    L = [f"# QA report — {Path(a.deck).name}", "", f"**{n_err} lỗi · {n_warn} cảnh báo** (lỗi phải về 0 trước khi giao)", "",
         "## Toàn deck"] + [f"- [{i['sev']}] {i['code']}: {i['msg']}" for i in deck_issues] + ["", "## Từng slide"]
    for r in res:
        L.append(f"### s{r['index']:02d} · layout={r['layout']} · ref={r['ref']} · {r['words']} từ · cỡ {r['sizes']}")
        for i in r["issues"]:
            L.append(f"- [{i['sev']}] {i['code']}: {i['msg']} {i['el']}")
        if not r["issues"]:
            L.append("- OK")
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    labels = [f"s{r['index']:02d} {r['layout'] or ''}" for r in res]
    contact_sheet(shots, out / "deck-sheet.png", labels=labels, title="Deck")
    if a.refs:
        refs = Path(a.refs)
        pairs, labs = [], []
        for r, s in zip(res, shots):
            if r["ref"]:
                rp = refs / f"{r['ref']}.png"
                if rp.exists():
                    pairs += [rp, s]
                    labs += [f"REF {r['ref']}", f"s{r['index']:02d} {r['layout'] or ''}"]
        if pairs:
            contact_sheet(pairs, out / "compare.png", labels=labs, cols=4, title="Reference vs Output (cặp trái-phải)")
    print(f"[qa] {n_err} lỗi, {n_warn} cảnh báo → {out}/report.md ; xem {out}/deck-sheet.png"
          + (f" và {out}/compare.png" if a.refs else ""))
    sys.exit(1 if n_err else 0)


# ----------------------------------------------------------------------------- export

def cmd_export(a):
    out = Path(a.out)
    (out / "png").mkdir(parents=True, exist_ok=True)
    with _browser() as (page, _):
        page.goto(Path(a.deck).resolve().as_uri())
        page.wait_for_load_state("networkidle")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(800)
        _prepare_static(page)
        page.evaluate("() => document.documentElement.classList.add('export-mode')")
        sel = a.selector
        shots = []
        for i, el in enumerate(page.query_selector_all(sel), 1):
            p = out / "png" / f"slide-{i:02d}.png"
            el.screenshot(path=str(p))
            shots.append(p)
        page.emulate_media(media="print")
        page.pdf(path=str(out / "deck.pdf"), width=f"{CANVAS_W}px", height=f"{CANVAS_H}px",
                 print_background=True, margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
        notes = page.evaluate(f"""() => [...document.querySelectorAll('{sel}')].map(s => {{
            const n = s.querySelector('aside.notes, [data-notes]'); return n ? n.textContent.trim() : ''; }})""")
    print(f"[export] {out}/deck.pdf + {len(shots)} PNG")
    if a.pptx:
        need("pptx", "python-pptx")
        from pptx import Presentation
        from pptx.util import Emu
        prs = Presentation()
        prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
        blank = prs.slide_layouts[6]
        for p, n in zip(shots, notes):
            s = prs.slides.add_slide(blank)
            s.shapes.add_picture(str(p), 0, 0, prs.slide_width, prs.slide_height)
            if n:
                s.notes_slide.notes_text_frame.text = n
        prs.save(str(out / "deck-image.pptx"))
        print(f"[export] {out}/deck-image.pptx (mỗi slide là 1 ảnh, giữ đúng thiết kế, kèm speaker notes; KHÔNG sửa chữ được)")


# ----------------------------------------------------------------------------- canva

CANVA_LAYERS_JS = r"""
(sel) => {
  const hex = c => { const m = (c.match(/[\d.]+/g) || ['0','0','0']).map(Number);
    return {hex: '#' + m.slice(0,3).map(v => Math.round(v).toString(16).padStart(2,'0')).join('').toUpperCase(), a: m.length > 3 ? m[3] : 1}; };
  const isBlock = el => getComputedStyle(el).display !== 'inline';
  const SKIP = 'aside.notes, [data-notes], svg, script, style, [data-canva-skip]';
  // chữ Canva không dựng lại đúng được (chữ gradient, chữ xoay/nghiêng) → giữ nguyên trong ảnh nền
  const asImage = (el, s) => { for (let q = el; q && q !== s.parentElement; q = q.parentElement) { const c = getComputedStyle(q);
      if (c.backgroundClip === 'text' || c.webkitBackgroundClip === 'text') return q;
      const m = c.transform.match(/^matrix\(([^)]+)\)/); if (m) { const v = m[1].split(',').map(Number); if (Math.abs(v[1]) > 1e-3 || Math.abs(v[2]) > 1e-3) return q; } }
    return null; };
  const slides = [...document.querySelectorAll(sel)];
  return slides.map((s, si) => {
    const sr = s.getBoundingClientRect();
    let kept = 0;
    // 1) khối chữ = tổ tiên gần nhất (kể cả chính nó) không phải display:inline
    const blocks = [];
    const walker = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walker.nextNode())) {
      if (!n.textContent.trim()) continue;
      const el = n.parentElement; if (!el) continue;
      if (el.closest('[data-canva-skip]')) { kept++; continue; }
      if (el.closest(SKIP)) continue;
      const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || cs.display === 'none') continue;
      const img = asImage(el, s); if (img) { img.setAttribute('data-canva-skip', 'auto'); kept++; continue; }
      el.setAttribute('data-canva-text', '');   // chỉ phần tử này bị ẩn chữ khi chụp ảnh nền
      let b = el; while (b !== s && !isBlock(b)) b = b.parentElement;
      if (!blocks.includes(b)) blocks.push(b);
    }
    const items = [];
    for (const b of blocks) {
      // 2) đi qua các text node của khối; chèn \n tại chỗ trình duyệt ngắt dòng; tách đoạn khi có khoảng hở ngang lớn
      const segs = [[]]; let last = null;   // last: rect ký tự gần nhất
      const tail = () => { const cur = segs[segs.length - 1]; return cur.length ? cur[cur.length - 1].text : '\n'; };
      const visit = node => {
        for (const c of node.childNodes) {
          if (c.nodeType === 3) {
            const raw = c.textContent; if (!raw.length) continue;
            const cs = getComputedStyle(c.parentElement);
            const fs = parseFloat(cs.fontSize);
            let out = ''; let started = false;
            const rects = [];
            for (let i = 0; i < raw.length; i++) {
              const ch = raw[i];
              if (/[ \t\n\r]/.test(ch)) { if (!/[ \n]$/.test(out || tail())) out += ' '; continue; }
              const rg = document.createRange(); rg.setStart(c, i); rg.setEnd(c, i + 1);
              const rc = [...rg.getClientRects()].find(r => r.width > 0 || r.height > 0);
              if (rc) {
                if (last) {
                  const sameLine = Math.abs((rc.top + rc.bottom) / 2 - (last.top + last.bottom) / 2) < 0.5 * Math.max(rc.height, last.height)
                                   || (rc.top < last.bottom && rc.bottom > last.top && rc.left >= last.left);
                  const wrapped = !sameLine && rc.left < last.left - 0.5 && rc.top > last.top + 0.3 * Math.min(rc.height, last.height);
                  if (!started && sameLine && rc.left - last.right > 0.8 * fs) {
                    // khoảng hở ngang lớn trên cùng một dòng (chú thích có ô màu inline-block, cột giả) → khối riêng
                    segs.push([]);
                  } else if (wrapped) {
                    const cur = segs[segs.length - 1];
                    if (out) out = out.replace(/ $/, '') + '\n';
                    else if (cur.length) cur[cur.length - 1].text = cur[cur.length - 1].text.replace(/ $/, '') + '\n';
                  }
                }
                last = rc; rects.push(rc);
              }
              started = true;
              out += ch;
            }
            if (!out) continue;
            const col = hex(cs.color);
            const t = cs.textTransform === 'uppercase' ? out.toUpperCase() : cs.textTransform === 'lowercase' ? out.toLowerCase() : out;
            segs[segs.length - 1].push({text: t, color: col.hex, alpha: col.a, family: cs.fontFamily.split(',')[0].replace(/["']/g, '').trim(),
              weight: parseInt(cs.fontWeight) || 400, size: fs, italic: cs.fontStyle === 'italic', rects});
          } else if (c.nodeType === 1) {
            if (c.tagName === 'BR') { const cur = segs[segs.length - 1]; if (cur.length) cur[cur.length - 1].text = cur[cur.length - 1].text.replace(/ $/, '') + '\n'; last = null; continue; }
            if (c.matches(SKIP)) continue;
            if (isBlock(c)) continue;   // khối con (kể cả inline-block có chữ) được xử lý như khối riêng
            visit(c);
          }
        }
      };
      visit(b);
      const bs = getComputedStyle(b);
      const br = b.getBoundingClientRect();
      const par = b.parentElement && b !== s ? b.parentElement : null;
      for (const spans of segs) {
        const rects = spans.flatMap(x => x.rects);
        if (!rects.length) continue;
        // Canva không giữ NBSP (vẫn ngắt dòng tại đó) → đổi thành dấu cách thường; chỗ xuống dòng đã chèn \n
        spans.forEach(x => { x.text = x.text.replace(/\u00a0/g, ' ').replace(/ {2,}/g, ' '); });
        spans[0].text = spans[0].text.replace(/^\s+/, '');
        spans[spans.length - 1].text = spans[spans.length - 1].text.replace(/\s+$/, '');
        const L = Math.min(...rects.map(r => r.left)), R = Math.max(...rects.map(r => r.right));
        const T = Math.min(...rects.map(r => r.top)), B = Math.max(...rects.map(r => r.bottom));
        const minC = Math.min(...rects.map(r => (r.top + r.bottom) / 2));
        const line1 = rects.filter(r => (r.top + r.bottom) / 2 < minC + 0.5 * r.height);
        const first = line1.reduce((a, r) => r.height > a.height ? r : a, line1[0]);
        // căn lề thị giác: text-align của khối, hoặc vị trí của khối co theo chữ trong khung cha (flex căn giữa, margin auto…)
        let align = ({start: 'start', left: 'start', right: 'end', end: 'end', center: 'center', justify: 'start'})[bs.textAlign] || 'start';
        if (/flex/.test(bs.display) && ((bs.flexDirection.startsWith('row') && bs.justifyContent === 'center') || (bs.flexDirection.startsWith('column') && bs.alignItems === 'center'))) align = 'center';
        const pl = parseFloat(bs.paddingLeft) + parseFloat(bs.borderLeftWidth), pr = parseFloat(bs.paddingRight) + parseFloat(bs.borderRightWidth);
        const contentW = br.width - pl - pr;
        if (par && segs.length === 1 && R - L >= contentW - 2) {   // khối co theo chữ → xem nó nằm đâu trong khung cha
          const ps = getComputedStyle(par); const pr2 = par.getBoundingClientRect();
          const cl = pr2.left + parseFloat(ps.paddingLeft) + parseFloat(ps.borderLeftWidth);
          const cr = pr2.right - parseFloat(ps.paddingRight) - parseFloat(ps.borderRightWidth);
          const bc = (br.left + br.right) / 2, pc = (cl + cr) / 2;
          // chỉ nhận căn giữa: khối nằm sát mép phải khung cha thường là do có icon/anh em bên trái, không phải căn phải
          if (cr - cl - br.width > 8 && Math.abs(bc - pc) < 2) align = 'center';
        }
        const lhPx = bs.lineHeight === 'normal' ? 1.2 * parseFloat(bs.fontSize) : parseFloat(bs.lineHeight);
        const lines = 1 + spans.reduce((a, x) => a + (x.text.match(/\n/g) || []).length, 0);
        items.push({
          spans: spans.map(({rects, ...x}) => x), align, lineHeightPx: lhPx, fontSize: parseFloat(bs.fontSize),
          letterSpacing: bs.letterSpacing === 'normal' ? 0 : parseFloat(bs.letterSpacing), lines,
          text: {left: L - sr.left, right: R - sr.left, top: T - sr.top, bottom: B - sr.top,
                 firstCenter: (first.top + first.bottom) / 2 - sr.top},
          cls: typeof b.className === 'string' ? b.className : ''
        });
      }
    }
    const notes = s.querySelector('aside.notes, [data-notes]');
    return {index: si + 1, id: s.id || null, layout: s.dataset.layout || null, keptAsImage: kept,
            bgColor: hex(getComputedStyle(s).backgroundColor).hex, items,
            notes: notes ? notes.textContent.replace(/\s+/g, ' ').trim() : ''};
  });
}
"""

# Ẩn bằng text-fill trong suốt chỉ trên phần tử có chữ đã tách (không dùng color: transparent → icon/SVG dùng
# currentColor giữ màu; không đặt trên cả slide → chữ giữ trong ảnh như chữ xoay, data-canva-skip không bị kế thừa ẩn theo)
HIDE_TEXT_CSS = """[data-canva-text] { -webkit-text-fill-color: transparent !important; text-shadow: none !important;
  text-decoration-color: transparent !important; }
aside.notes, [data-notes] { display: none !important; }"""


def cmd_canva_layers(a):
    """deck.html → layers.json (khối chữ, toạ độ, run, notes) + bg/bg-NN.png (slide đã ẩn chữ)."""
    out = Path(a.out)
    (out / "bg").mkdir(parents=True, exist_ok=True)
    with _browser() as (page, console):
        page.goto(Path(a.deck).resolve().as_uri())
        page.wait_for_load_state("networkidle")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(800)
        _prepare_static(page)
        data = page.evaluate(CANVA_LAYERS_JS, a.selector)
        page.add_style_tag(content=HIDE_TEXT_CSS)
        page.wait_for_timeout(300)
        for i, el in enumerate(page.query_selector_all(a.selector), 1):
            el.screenshot(path=str(out / "bg" / f"bg-{i:02d}.png"))
    meta = {"canvas": [CANVAS_W, CANVAS_H], "deck": str(Path(a.deck).resolve()), "slides": data}
    save_json(meta, out / "layers.json")
    fams = Counter(sp["family"] for s in data for it in s["items"] for sp in it["spans"])
    print(f"[canva-layers] {len(data)} slide, {sum(len(s['items']) for s in data)} khối chữ → {out}/layers.json ; ảnh nền → {out}/bg/")
    print("[canva-layers] font dùng: " + ", ".join(f"{f} ({n} run)" for f, n in fams.most_common()))
    for s in data:
        print(f"  s{s['index']:02d} {s['layout'] or '-'}: {len(s['items'])} khối"
              + (f" · {s['keptAsImage']} đoạn chữ giữ trong ảnh nền" if s.get("keptAsImage") else "")
              + ("" if s["notes"] else " · KHÔNG có notes"))


# Độ rộng chữ của Canva so với Chrome, đo thật (18/12/2026): Fraunces rộng hơn rõ rệt.
# Hộp chữ chỉ cần đủ rộng cho dòng dài nhất vì chỗ xuống dòng đã được chèn sẵn bằng \n.
KNOWN_SLACK = {"fraunces": 1.25, "inter": 1.08}
DEFAULT_SLACK = 1.15
CANVA_WEIGHT = [(450, "normal"), (550, "medium"), (650, "semibold"), (10000, "bold")]  # 4 giá trị đã thử trên Canva


def _canva_weight(w):
    return next(name for lim, name in CANVA_WEIGHT if int(w) < lim)


def _parse_font_maps(specs):
    """--font 'Fraunces=Fraunces@1.25' | 'Inter=YAFdJvSyp_k,3' → {css_lower: (query_or_ref, slack|None)}"""
    out = {}
    for sp in specs or []:
        k, _, v = sp.partition("=")
        q, _, sl = (v or k).partition("@")
        out[k.strip().lower()] = (q.strip(), float(sl) if sl else None)
    return out


def cmd_canva_code(a):
    """layers.json + media.json → code/sNN.js (thân hàm cho edit-design-v2) + plan.md (dự báo chỗ cần kiểm)."""
    d = Path(a.dir)
    L = json.loads((d / "layers.json").read_text(encoding="utf-8"))
    slides = L["slides"] if isinstance(L, dict) else L
    media = json.loads(Path(a.media).read_text(encoding="utf-8")) if a.media and Path(a.media).exists() else {}
    fmap = _parse_font_maps(a.font)
    fams = sorted({sp["family"] for s in slides for it in s["items"] for sp in it["spans"]}, key=str.lower)
    fonts_js = {f: fmap.get(f.lower(), (f, None))[0] for f in fams}

    def slack(fam):
        user = fmap.get(fam.lower(), (None, None))[1]
        return user or KNOWN_SLACK.get(fam.lower(), DEFAULT_SLACK)

    (d / "code").mkdir(exist_ok=True)
    plan = [f"# Kế hoạch dựng Canva — {len(slides)} trang", "",
            "Font (CSS → Canva): " + ", ".join(f"{k} → `{v}` (nới ×{slack(k)})" for k, v in fonts_js.items()), "",
            "Dự báo dưới đây tính theo công thức hộp chữ của Canva (dòng cuối ≈ 1,19 × cỡ chữ), chỉ để biết trước chỗ cần nhìn.",
            "`layout_warnings` Canva trả về sau mỗi lần áp mới là thước đo thật.", ""]
    for s in slides:
        key = f"{s['index']:02d}"
        T, boxes = [], []
        for it in s["items"]:
            sp = [x for x in it["spans"] if x["text"]]
            if not sp:
                continue
            S = it["fontSize"]; lhm = it["lineHeightPx"] / S
            tx = it["text"]; tw = tx["right"] - tx["left"]
            maxS = max(x["size"] for x in sp)
            k = max(slack(x["family"]) for x in sp)
            width = tw * k + 10
            align = it["align"]
            if align == "start":
                left = tx["left"]
            elif align == "end":
                left = tx["right"] - width
            else:
                left = (tx["left"] + tx["right"]) / 2 - width / 2
            top = tx["firstCenter"] - lhm * maxS / 2
            runs = []
            for x in sp:
                r = {"text": x["text"], "color": x["color"], "w": _canva_weight(x["weight"]), "f": x["family"], "s": round(x["size"], 2)}
                if x["italic"]:
                    r["i"] = 1
                if runs and all(runs[-1].get(q) == r.get(q) for q in ("color", "w", "f", "s", "i")):
                    runs[-1]["text"] += r["text"]
                else:
                    runs.append(r)
            n = it["lines"]
            h = (n - 1) * lhm * maxS + 1.19 * maxS
            T.append({"top": round(top, 1), "left": round(left, 1), "width": round(width, 1), "size": round(S, 2),
                      "lh": round(lhm, 3), "ls": round(it["letterSpacing"] / S, 4), "align": align, "runs": runs})
            boxes.append({"t": top, "b": top + h, "l": left, "r": left + width, "tb": tx["bottom"], "tt": tx["top"],
                          "tl": tx["left"], "tr": tx["right"], "txt": "".join(r["text"] for r in runs).replace("\n", " ")[:32]})
        # thu hẹp hộp khi phần nới đè sang khối cùng hàng (cột, chú thích) → tránh cảnh báo overlap giả
        for i, A in enumerate(boxes):
            for j, B in enumerate(boxes):
                if i == j or not (A["t"] < B["b"] and B["t"] < A["b"]):
                    continue
                if B["tl"] >= A["tr"] and A["r"] > B["tl"] - 6 and T[i]["align"] == "start":
                    A["r"] = max(A["tr"] + 4, B["tl"] - 6); T[i]["width"] = round(A["r"] - A["l"], 1)
                if B["tr"] <= A["tl"] and A["l"] < B["tr"] + 6 and T[i]["align"] == "end":
                    A["l"] = min(A["tl"] - 4, B["tr"] + 6); T[i]["left"] = round(A["l"], 1); T[i]["width"] = round(A["r"] - A["l"], 1)
        risks = []
        for i, A in enumerate(boxes):
            for j, B in enumerate(boxes):
                if j <= i:
                    continue
                ov_x = min(A["r"], B["r"]) - max(A["l"], B["l"])
                ov_y = min(A["b"], B["b"]) - max(A["t"], B["t"])
                if ov_x > 4 and ov_y > 2:
                    up, lo = (A, B) if A["t"] <= B["t"] else (B, A)
                    risks.append(f"«{up['txt']}» có thể chồng «{lo['txt']}» ~{ov_y:.0f}px → nếu Canva báo overlap: move khối dưới xuống {ov_y + 4:.0f}px hoặc thu hẹp khối trên")
        mid = media.get(key)
        notes = s.get("notes", "")
        js = [
            "const ops = [];",
            f"const T = {json.dumps(T, ensure_ascii=False)};",
            f"const NOTES = {json.dumps(notes, ensure_ascii=False)};",
            f"const FONTS = {json.dumps(fonts_js, ensure_ascii=False)};",
            "const pg = describe_page();",
            "const P = pg ? pg.page_id : null;",
            "if (!P) return ops;",
            "const REF = {};",
            "for (const [fam, q] of Object.entries(FONTS)) {",
            "  if (/^[A-Za-z0-9_-]+,\\d+$/.test(q)) { REF[fam] = q; continue; }",
            "  const f = search_fonts(q);",
            "  REF[fam] = f && f.name && f.name.toLowerCase().includes(q.toLowerCase()) ? f.fontRef : undefined;",
            "}",
        ]
        if s["index"] == 1 and a.clear_first_page:
            js.append("for (const e of (pg.elements || [])) ops.push(remove({ locator_id: e.id }));  // xoá element của trang mẫu đã copy")
        if s["index"] == 1 and a.title:
            js.append(f"ops.push(update_title({{ title: {json.dumps(a.title, ensure_ascii=False)} }}));")
        js.append(f"ops.push(set_background({{ page_id: P, media_id: {json.dumps(mid)} }}));" if mid
                  else f"ops.push(set_background({{ page_id: P, color: {json.dumps(s.get('bgColor') or '#FFFFFF')} }}));  // chưa có media_id cho trang này")
        js += [
            "for (const t of T) {",
            "  const b = t.runs[0];",
            "  const base = { page_id: P, top: t.top, left: t.left, width: t.width, font_size: b.s, color: b.color,",
            "    font_ref: REF[b.f], font_weight: b.w, font_style: b.i ? 'italic' : undefined, text_align: t.align,",
            "    line_height: t.lh, letter_spacing: t.ls };",
            "  if (t.runs.length === 1) ops.push(add_text({ ...base, text: b.text }));",
            "  else ops.push(add_text({ ...base, font_size: t.size, spans: t.runs.map(r => ({ text: r.text, color: r.color,",
            "    font_weight: r.w, font_ref: REF[r.f], font_size: r.s, font_style: r.i ? 'italic' : undefined })) }));",
            "}",
            "if (NOTES) ops.push(replace_speaker_notes({ page_id: P, notes: NOTES }));",
        ]
        if s["index"] == 1 and a.add_pages:
            bgc = slides[1].get("bgColor", "#FFFFFF") if len(slides) > 1 else "#FFFFFF"
            js.append(f"for (let i = 0; i < {len(slides) - 1}; i++) ops.push(add_page({{ width: {CANVAS_W}, height: {CANVAS_H}, background_color: {json.dumps(bgc)} }}));")
        js.append("return ops;")
        (d / "code" / f"s{key}.js").write_text("\n".join(js) + "\n", encoding="utf-8")
        plan.append(f"## Trang {s['index']} · {s.get('layout') or '-'} · {len(T)} khối chữ" + ("" if mid else " · **thiếu media_id**")
                    + ("" if notes else " · không có notes"))
        plan += [f"- {r}" for r in risks] or ["- không dự báo chồng"]
        plan.append("")
    (d / "plan.md").write_text("\n".join(plan), encoding="utf-8")
    miss = [f"{s['index']:02d}" for s in slides if f"{s['index']:02d}" not in media]
    print(f"[canva-code] {len(slides)} file → {d}/code/ ; đọc {d}/plan.md trước khi áp"
          + (f" ; THIẾU media_id cho trang {', '.join(miss)} (sẽ dùng màu nền)" if miss else ""))


def cmd_canva_upload(a):
    """POST ảnh lên uploadUrl (lấy từ công cụ MCP create-upload-url) → mediaId, ghi vào media.json."""
    import urllib.error
    import urllib.request
    f = Path(a.file)
    m = re.search(r"(\d+)", f.stem)
    key = a.key or (f"{int(m.group(1)):02d}" if m else f.stem)
    req = urllib.request.Request(a.url, data=f.read_bytes(), method="POST",
                                 headers={"Content-Type": "application/octet-stream"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            body = json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"[canva-upload] HTTP {e.code}: {e.read()[:200]!r}. URL tải lên chỉ dùng được 1 lần và hết hạn sau ~30 phút: "
                 "gọi lại create-upload-url lấy URL mới rồi chạy lại.")
    except urllib.error.URLError as e:
        sys.exit(f"[canva-upload] Lỗi mạng: {e.reason}. Kiểm kết nối rồi chạy lại với URL mới (URL cũ có thể đã bị dùng).")
    mid = body.get("mediaId")
    if not mid:
        sys.exit(f"[canva-upload] Không có mediaId trong phản hồi {body} (PDF/tệp khác ảnh trả về fileId, không dùng làm nền được).")
    mp = Path(a.media)
    media = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
    media[key] = mid
    mp.write_text(json.dumps(media, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[canva-upload] {f.name} → {mid} (trang {key}) ; {mp}")


def cmd_sheet(a):
    contact_sheet(a.images, Path(a.out), cols=a.cols, title=a.title)
    print(f"[sheet] {a.out}")


def main():
    ap = argparse.ArgumentParser(prog="deckkit", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("ingest"); p.add_argument("sources", nargs="+"); p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_ingest)
    p = sub.add_parser("sheet"); p.add_argument("images", nargs="+"); p.add_argument("--out", required=True)
    p.add_argument("--cols", type=int, default=4); p.add_argument("--title"); p.set_defaults(fn=cmd_sheet)
    p = sub.add_parser("specimen"); p.add_argument("tokens"); p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_specimen)
    p = sub.add_parser("qa"); p.add_argument("deck"); p.add_argument("--tokens"); p.add_argument("--out", required=True)
    p.add_argument("--refs", help="thư mục ảnh trang mẫu (ingest/pages) để dựng compare.png theo data-ref")
    p.set_defaults(fn=cmd_qa)
    p = sub.add_parser("export"); p.add_argument("deck"); p.add_argument("--out", required=True)
    p.add_argument("--pptx", action="store_true"); p.add_argument("--selector", default=".slide")
    p.set_defaults(fn=cmd_export)
    p = sub.add_parser("canva-layers", help="tách deck thành ảnh nền không chữ + khối chữ cho Canva")
    p.add_argument("deck"); p.add_argument("--out", required=True); p.add_argument("--selector", default=".slide")
    p.set_defaults(fn=cmd_canva_layers)
    p = sub.add_parser("canva-upload", help="POST ảnh lên uploadUrl của create-upload-url, ghi mediaId vào media.json")
    p.add_argument("file"); p.add_argument("--url", required=True); p.add_argument("--media", required=True)
    p.add_argument("--key", help="khoá trang (mặc định lấy số trong tên file: bg-03.png → 03)")
    p.set_defaults(fn=cmd_canva_upload)
    p = sub.add_parser("canva-code", help="sinh mã edit-design-v2 từng trang từ layers.json + media.json")
    p.add_argument("dir", help="thư mục chứa layers.json (đầu ra của canva-layers)")
    p.add_argument("--media", help="media.json {\"01\": \"MA...\"}")
    p.add_argument("--font", action="append", help="'CSS family=Canva query hoặc fontRef@độ nới', lặp lại được")
    p.add_argument("--title", help="đổi tên design (chèn vào trang 1)")
    p.add_argument("--clear-first-page", action="store_true", help="trang 1 xoá mọi element có sẵn (bản copy trang mẫu)")
    p.add_argument("--add-pages", action="store_true", help="trang 1 thêm N-1 trang trắng cho các slide còn lại")
    p.set_defaults(fn=cmd_canva_code)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
