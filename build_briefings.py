#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bloodstrike 竞品动态看板 —— 数据构建脚本（机械提取，可反复重跑，不依赖 LLM）。

读 `BSM- ingame event&competitor movement/竞品动态_*.xlsx` 全部文件，
规整字段 → 去重 → 合并近重复 → 合并精确来源(resolved_sources.json) → 输出 briefings.json。

之后每次追加新一期 xlsx，重跑本脚本即可：`python3 build_briefings.py`
新条目的来源未在 resolved_sources.json 命中时，自动退化为「域名首页」链接。
"""
import os, re, json, glob

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(HERE, "data")
RESOLVED_FILE = os.path.join(HERE, "resolved_sources.json")
OUT_JSON = os.path.join(HERE, "briefings.json")
I18N_FILE = os.path.join(HERE, "i18n_en.json")
YEAR = 2026

WATCHLIST = ["Free Fire", "PUBG Mobile", "Call of Duty: Mobile", "PUBG Mobile Flash"]

DOMAIN_MAP = {
    "gamespress": "gamespress.com", "dostgame": "dostgame.com",
    "teknoblog": "teknoblog.com", "technopat": "technopat.net",
    "memuplay": "memuplay.com", "novatopup": "novatopup.com",
    "bluestacks": "bluestacks.com", "idcgames": "idcgames.com",
    "pokde": "pokde.net", "heraldodemexico": "heraldodemexico.com.mx",
    "weixin": "weixin.qq.com",
}
TOOL_MARKERS = ["广大大", "first_seen", "公众号"]
# 跳过：无日期 / 下期预告 / 续接存根 / 未定占位
SKIP_NOTE = ["下期预告", "续接", "不重复展开"]
SKIP_EVENT = ["续接", "不重复展开", "详见「", "未获官方确认"]


def norm_game(g):
    g = re.sub(r"\s+", " ", str(g).strip())
    if "Flash" in g or "轻量" in g:
        return "PUBG Mobile Flash"
    if g.startswith("Call of Duty") or "cod" in g.lower():
        return "Call of Duty: Mobile"
    if "pubg" in g.lower():
        return "PUBG Mobile"
    if "free fire" in g.lower():
        return "Free Fire"
    return g


def norm_date(s, year=YEAR):
    s = str(s).strip().replace("~", "–").replace("～", "–")
    m = re.search(r"(\d{1,2})[/.\-](\d{1,2})", s)
    if not m:
        return None
    mo, d = int(m.group(1)), int(m.group(2))
    return f"{year}-{mo:02d}-{d:02d}"


def _mech_title(e):
    e = str(e).strip()
    for sep in ["：", ":", "。", "；"]:
        i = e.find(sep)
        if i >= 6:
            e = e[:i]
            break
    e = re.sub(r"[（(][^（）()]*[）)]", "", e).strip()
    e = re.sub(r"[，,]\s*$", "", e).strip()
    for a, b in [("「", "」"), ("《", "》"), ("“", "”")]:
        if e.count(a) != e.count(b):
            e = e.replace(a, "").replace(b, "")
    if len(e) > 56:
        e = e[:56].rstrip("，, ") + "…"
    return e


def build_title(it):
    e = it["event"]
    if e.startswith("Flash 轻量客户端全球上线"):
        return "Flash 全球上线：MENA 营销与素材量" if ("Davido" in e or "素材量" in (it["note"] or "")) \
            else "Flash 全球上线：轻量客户端规格与互通"
    if "Midnight Hunters" in e:
        end = ("结束" in e) or ("持续至" in it["raw_date"])
        return "版本 4.6「Midnight Hunters / Bloodline Awakening」" + ("赛季结束" if end else "模式上线")
    if e.startswith("OB56 测试服"):
        return "OB56 测试服（Advance Server）" + ("结束" if "结束" in e else "开启")
    return _mech_title(e)


def parse_sources(src):
    if not src:
        return []
    tokens = re.split(r"\s+/\s+|、|，|,|；|;|\n", str(src))
    out = []
    for t in tokens:
        t = t.strip()
        if not t:
            continue
        is_tool = any(m in t for m in TOOL_MARKERS)
        note = ""
        m = re.search(r"[（(]([^（）()]*)[)）]\s*$", t)
        base = t
        if m:
            note = m.group(1).strip()
            base = t[: m.start()].strip()
        dm = re.search(r"([a-zA-Z0-9\-]+(?:\.[a-zA-Z0-9\-]+)+)", base)
        if dm and re.search(r"[a-zA-Z]{2,4}$", dm.group(1)):
            domain = dm.group(1).lower().rstrip(".")
            name = (base[: dm.start()].strip() or domain)
            if note:
                name = f"{name}（{note}）"
            out.append({"name": name, "domain": domain, "tool": False})
        else:
            low = base.lower()
            matched = next((d for k, d in DOMAIN_MAP.items() if k in low), None)
            if matched:
                out.append({"name": base, "domain": matched, "tool": False})
            elif is_tool:
                out.append({"name": base, "domain": None, "tool": True})
            else:
                out.append({"name": base, "domain": None, "tool": False})
    return out


def rows_from_xlsx(path):
    import openpyxl
    out = []
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for ws in wb.worksheets:
        data = list(ws.iter_rows(values_only=True))
        hdr = next((i for i, r in enumerate(data) if r and r[0] and str(r[0]).strip() == "竞品"), None)
        if hdr is None:
            continue
        for r in data[hdr + 1:]:
            if not r or not r[0] or not str(r[0]).strip():
                continue
            comp = str(r[0]).strip()
            if comp in ("竞品", "合计", "小计", "说明"):
                continue
            event = str(r[3]).strip() if len(r) > 3 and r[3] else ""
            if not event:
                continue
            raw_date = str(r[2]).strip() if len(r) > 2 and r[2] else ""
            out.append({
                "game": norm_game(comp),
                "region": str(r[1]).strip() if len(r) > 1 and r[1] else "",
                "date": norm_date(raw_date),
                "raw_date": raw_date,
                "event": event,
                "sources": parse_sources(r[4] if len(r) > 4 else ""),
                "note": str(r[5]).strip() if len(r) > 5 and r[5] else "",
            })
    wb.close()
    return out


def merge_near_dupes(items):
    # 合并两条「Call of the Dead」
    cod = [it for it in items if it["event"].startswith("活动「Call of the Dead」")]
    if len(cod) >= 2:
        base = cod[0].copy()
        seen = set()
        uniq = []
        for it in cod:
            for s in it["sources"]:
                k = s["domain"] or s["name"]
                if k in seen:
                    continue
                seen.add(k)
                uniq.append(s)
        base["sources"] = uniq
        base["event"] = "活动「Call of the Dead」（Día de Muertos）开启并持续：收集 Howlbones，100 个兑换 K-9 Unit 技能皮肤（Fantasma / Ghost · 骷髅犬 Xolo）"
        base["note"] = "官方+媒体；10/23–11/11"
        items = [it for it in items if not it["event"].startswith("活动「Call of the Dead」")] + [base]
    return items


def item_key(it):
    return f"{it['game']}||{it['date']}||{build_title(it)}"


def main():
    files = sorted(set(
        f for f in glob.glob(os.path.join(SRC_DIR, "竞品动态_*.xlsx"))
        if not os.path.basename(f).startswith(".~")
    ))
    raw = []
    for f in files:
        raw.extend(rows_from_xlsx(f))

    # 跳过规则
    raw = [it for it in raw if it["date"]]
    raw = [it for it in raw
           if not any(k in it["note"] for k in SKIP_NOTE)
           and not any(k in it["event"] for k in SKIP_EVENT)]

    # 精确去重
    seen, items = set(), []
    for it in raw:
        sig = (it["game"], it["date"], it["event"])
        if sig in seen:
            continue
        seen.add(sig)
        items.append(it)

    items = merge_near_dupes(items)
    items.sort(key=lambda x: (x["date"] or "", x["game"]))

    resolved = {}
    if os.path.exists(RESOLVED_FILE):
        with open(RESOLVED_FILE, encoding="utf-8") as fh:
            resolved = json.load(fh)

    i18n = {}
    if os.path.exists(I18N_FILE):
        with open(I18N_FILE, encoding="utf-8") as fh:
            i18n = json.load(fh)

    final, hit, tot = [], 0, 0
    for it in items:
        key = item_key(it)
        summary = it["event"] + (f"（{it['note']}）" if it["note"] else "")
        if key in resolved:
            srcs = []
            for s in resolved[key]:
                tot += 1
                if s.get("url"):
                    hit += 1
                srcs.append({"name": s["name"], "url": s.get("url") or None})
        else:
            srcs = []
            for s in it["sources"]:
                tot += 1
                if s["tool"] or not s["domain"]:
                    srcs.append({"name": s["name"], "url": None})
                else:
                    srcs.append({"name": s["name"], "url": f"https://{s['domain']}"})
        srcs = [s for s in srcs if s["url"] or s["name"]]
        item_out = {
            "game": it["game"], "region": it["region"], "date": it["date"],
            "title": build_title(it), "summary": summary, "sources": srcs,
            "_key": key, "_raw_date": it["raw_date"],
        }
        en = i18n.get(key) or {}
        if en.get("title"):
            item_out["title_en"] = en["title"]
        if en.get("summary"):
            item_out["summary_en"] = en["summary"]
        final.append(item_out)

    data = {
        "updated_at": max((it["date"] or "") for it in final) or "",
        "watchlist": WATCHLIST,
        "items": [{k: v for k, v in it.items() if not k.startswith("_")} for it in final],
    }
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

    print(f"文件 {len(files)} 份 | 去重后 {len(items)} 条 | 精确链接命中 {hit}/{tot}")
    print(f"已写 {OUT_JSON}\n=== 条目（key）===")
    for it in final:
        print(f"[{it['_raw_date']}] {it['_key']}")
        print(f"      来源: " + " / ".join(f"{s['name']}→{s['url'] or '❓'}" for s in it["sources"]))


if __name__ == "__main__":
    main()
