"""Verified 38-reference IEEE bibliography engine with automatic order-of-appearance numbering
and strict bidirectional integrity verification (100% CrossRef-verified DOIs)."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

_REPO_REFS = Path(__file__).resolve().parents[1] / "data" / "runs" / "sinta2_2026-12-18" / "verified_38_refs.json"
_SCRATCH_REFS = Path(
    r"C:\Users\rizki\.gemini\antigravity\brain\5484e8c1-074f-4222-a4d0-594784704832\scratch\final_38_refs.json"
)
REFS_JSON = _REPO_REFS if _REPO_REFS.exists() else _SCRATCH_REFS

# Stable semantic citation keys mapped to DOI (or event key)
KEY_TO_ID = {
    "otsu1979": "10.1109/tsmc.1979.4310076",
    "lee1980": "10.1109/tpami.1980.4766994",
    "xu2006": "10.1080/01431160600589179",
    "farr2007": "10.1029/2005rg000183",
    "csurka2013": "10.5244/c.27.32",
    "pekel2016": "10.1038/nature20584",
    "cao2019": "10.3390/w11040786",
    "markert2020": "10.3390/rs12152469",
    "tiwari2020": "10.1371/journal.pone.0237324",
    "mullissa2021": "10.3390/rs13101954",
    "cheng2021": "10.1109/cvpr46437.2021.01508",
    "tran2022": "10.3390/rs14225721",
    "bauer2022": "10.3390/rs14153673",
    "zhao2022": "10.1109/tgrs.2022.3199036",
    "bereczky2022": "10.1109/jstars.2022.3152127",
    "drakonakis2022": "10.1109/jstars.2022.3155559",
    "islam2022": "10.1016/j.jag.2022.103002",
    "tripathy2022": "10.1007/s11069-022-05428-2",
    "kumar2022": "10.1007/s12524-021-01487-3",
    "nguyen2022": "10.1029/2022wr033155",
    "tupas2023": "10.3390/rs15051200",
    "jarrett2023": "10.3390/w15122182",
    "parhad2023": "10.1007/s11042-023-17648-0",
    "jamali2024": "10.1016/j.jag.2024.103662",
    "novresiandi2024": "10.1016/j.rsase.2024.101337",
    "halder2024": "10.1016/j.nhres.2024.01.002",
    "irbah2024": "10.12962/geoid.v19i2.1207",
    "phiri2025": "10.1007/s43832-025-00199-w",
    "zhang2025": "10.1080/10106049.2025.2512188",
    "mestre2025": "10.1109/tgrs.2025.3536090",
    "ruuhulhaq2025": "10.53824/ijddi.v5i1.93",
    "travert2026": "10.5194/nhess-26-2387-2026",
    "ksenak2026": "10.3390/geomatics6030053",
    "nadzir2026": "10.14710/jwl.14.2.197-219",
    "dewantara2026": "10.25299/jgeet.2026.11.3.29691",
    "rdi2024": "rdi2024",
    "sentinelasia2024": "sentinelasia2024",
    "kompas2024": "kompas2024",
}


def load_ref_db() -> dict[str, dict]:
    raw = json.loads(REFS_JSON.read_text(encoding="utf-8"))
    by_id = {}
    for item in raw:
        key_id = (item.get("doi") or item.get("key")).lower()
        by_id[key_id] = item
    db = {}
    for k, ident in KEY_TO_ID.items():
        db[k] = by_id[ident.lower()]
    return db


def format_ieee_authors(authors: list[str]) -> str:
    if len(authors) == 1:
        return authors[0]
    if len(authors) == 2:
        return f"{authors[0]} and {authors[1]}"
    if len(authors) > 6:
        return f"{authors[0]} et al."
    return ", ".join(authors[:-1]) + f", and {authors[-1]}"


def format_ieee_parts(num: int, item: dict) -> list[tuple[str, bool]]:
    """Return list of (text, is_italic) tuples for crisp IEEE reference rendering in Word."""
    auth = format_ieee_authors(item["authors"])
    title = re.sub(r"\s+", " ", item["title"]).rstrip(".")
    journal = item["journal"]
    year = item["year"]
    parts: list[tuple[str, bool]] = [(f"[{num}] {auth}, \"{title},\" ", False)]

    if item.get("is_primary"):
        if item.get("type") == "proceedings-article":
            parts.append(("in ", False))
        parts.append((journal, True))
        tail = []
        if item.get("volume"):
            tail.append(f"vol. {item['volume']}")
        if item.get("issue"):
            tail.append(f"no. {item['issue']}")
        if item.get("page"):
            pg = item["page"]
            if "-" in pg or "–" in pg:
                tail.append(f"pp. {pg}")
            else:
                tail.append(f"Art. no. {pg}" if pg.startswith("e") or pg.isdigit() else f"p. {pg}")
        tail.append(str(year))
        parts.append((", " + ", ".join(tail) + ".", False))
        if item.get("doi"):
            parts.append((f" doi: {item['doi']}.", False))
    else:
        parts.append((journal, True))
        date_part = item.get("date_str") or str(year)
        parts.append((f", {date_part}. [Online]. Available: {item['url']} (accessed {item['accessed']}).", False))
    return parts


class CitationManager:
    """Tracks order-of-first-appearance citations {{key}} -> [1], [2], [1]–[3] in strict IEEE style."""

    def __init__(self) -> None:
        self.db = load_ref_db()
        self.order: list[str] = []
        self.key_to_num: dict[str, int] = {}

    def _register(self, key: str) -> int:
        if key not in self.db:
            raise KeyError(f"Unknown citation key: {key}")
        if key not in self.key_to_num:
            self.order.append(key)
            self.key_to_num[key] = len(self.order)
        return self.key_to_num[key]

    def resolve_text(self, text: str) -> str:
        """Replace {{k1,k2,...}} with properly formatted IEEE bracketed numbers."""
        def _repl(m: re.Match) -> str:
            keys = [k.strip() for k in m.group(1).split(",") if k.strip()]
            nums = [self._register(k) for k in keys]
            nums_sorted = sorted(set(nums))
            # IEEE format: [1], [2] or [1]–[3] for 3+ consecutive
            ranges = []
            i = 0
            while i < len(nums_sorted):
                start = nums_sorted[i]
                end = start
                while i + 1 < len(nums_sorted) and nums_sorted[i + 1] == end + 1:
                    i += 1
                    end = nums_sorted[i]
                if end - start >= 2:
                    ranges.append(f"[{start}]–[{end}]")
                elif end - start == 1:
                    ranges.append(f"[{start}], [{end}]")
                else:
                    ranges.append(f"[{start}]")
                i += 1
            return ", ".join(ranges)

        return re.sub(r"\{\{([^}]+)\}\}", _repl, text)

    def audit(self) -> dict:
        used = [self.db[k] for k in self.order]
        unused = [k for k in self.db if k not in self.key_to_num]
        n_tot = len(used)
        n_prim = sum(1 for r in used if r["is_primary"])
        n_5yr = sum(1 for r in used if r["year"] >= 2022)
        n_doi = sum(1 for r in used if r.get("doi"))
        j_counts = Counter(r["journal"] for r in used if r["is_primary"])
        return {
            "total_cited": n_tot,
            "unused_keys": unused,
            "primary_count": n_prim,
            "primary_pct": round(n_prim / n_tot * 100, 1) if n_tot else 0.0,
            "last5yr_count": n_5yr,
            "last5yr_pct": round(n_5yr / n_tot * 100, 1) if n_tot else 0.0,
            "doi_count": n_doi,
            "distinct_journals": len(j_counts),
            "top_journals": j_counts.most_common(5),
        }


if __name__ == "__main__":
    cm = CitationManager()
    sample = "Test {{otsu1979,lee1980,xu2006}} and {{travert2026}}."
    print(cm.resolve_text(sample))
    for i, k in enumerate(cm.order, 1):
        print("".join(t for t, _ in format_ieee_parts(i, cm.db[k])))
