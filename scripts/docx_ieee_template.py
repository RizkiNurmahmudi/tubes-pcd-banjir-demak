"""Reusable IEEE / JOIV SINTA 2 two-column A4 Word (.docx) builder with:
- Full-width 1-column sections for wide tables & multi-panel figures (fixes Comment #11)
- w:cantSplit + keep_with_next + w:tblHeader so NO table breaks across pages or wraps decimals
- Clean version vs Highlighted/Revision-Tagged version from identical single source
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


def _set_section_columns(section, num_cols: int, space_cm: float = 0.6) -> None:
    sectPr = section._sectPr
    cols = sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sectPr.append(cols)
    cols.set(qn("w:num"), str(num_cols))
    cols.set(qn("w:space"), str(int(space_cm * 567)))
    if num_cols > 1:
        cols.set(qn("w:equalWidth"), "1")


def _configure_a4_margins(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.85)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(1.55)
    section.right_margin = Cm(1.55)


def _add_page_number_field(paragraph) -> None:
    run = paragraph.add_run("Page ")
    run.font.name = "Times New Roman"
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "end")

    r2 = paragraph.add_run()
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(8.5)
    r2.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    r2._r.append(fld1)
    r2._r.append(instr)
    r2._r.append(fld2)


def _set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _set_cell_margins(cell, top_dxa: int = 45, bottom_dxa: int = 45, left_dxa: int = 65, right_dxa: int = 65) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top_dxa), ("bottom", bottom_dxa), ("left", left_dxa), ("right", right_dxa)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def _set_ieee_table_borders(table) -> None:
    """Clean IEEE booktabs-style horizontal borders (thick top/header/bottom, subtle inside)."""
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    spec = {
        "top": ("single", "10", "1E293B"),
        "bottom": ("single", "10", "1E293B"),
        "insideH": ("single", "4", "CBD5E1"),
        "left": ("none", "0", "auto"),
        "right": ("none", "0", "auto"),
        "insideV": ("none", "0", "auto"),
    }
    for side, (val, sz, color) in spec.items():
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def _set_fixed_table_layout(table, col_widths_cm: list[float]) -> None:
    """Force Word fixed table layout and exact total width so decimal columns never wrap."""
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    total_dxa = int(round(sum(col_widths_cm) * 566.929))
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")


def _set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def _set_row_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def _set_paragraph_bottom_border(p, color: str = "1E293B", sz: str = "8") -> None:
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    bot.set(qn("w:val"), "single")
    bot.set(qn("w:sz"), sz)
    bot.set(qn("w:space"), "4")
    bot.set(qn("w:color"), color)
    pBdr.append(bot)
    pPr.append(pBdr)


def _set_paragraph_top_border(p, color: str = "1E293B", sz: str = "8") -> None:
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    top = OxmlElement("w:top")
    top.set(qn("w:val"), "single")
    top.set(qn("w:sz"), sz)
    top.set(qn("w:space"), "4")
    top.set(qn("w:color"), color)
    pBdr.append(top)
    pPr.append(pBdr)


def _apply_run_highlight(run, color: str = "yellow") -> None:
    rPr = run._r.get_or_add_rPr()
    hl = OxmlElement("w:highlight")
    hl.set(qn("w:val"), color)
    rPr.append(hl)


class JournalDocBuilder:
    """High-level builder for JOIV / SINTA 2 English IEEE two-column manuscripts."""

    def __init__(self, highlight_mode: bool = False, header_title: str = "") -> None:
        self.highlight_mode = highlight_mode
        self.doc = docx.Document()
        normal = self.doc.styles["Normal"]
        normal.font.name = "Times New Roman"
        normal.font.size = Pt(9.5)
        normal.paragraph_format.line_spacing = 1.06
        normal.paragraph_format.space_after = Pt(3.5)

        sec0 = self.doc.sections[0]
        _configure_a4_margins(sec0)
        _set_section_columns(sec0, 1)
        sec0.different_first_page_header_footer = False

        # Running header & footer
        hdr = sec0.header
        hp = hdr.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run(header_title or "JOIV : Int. J. Inform. Visualization (SINTA 2 Template) — Revised Manuscript")
        hrun.font.name = "Times New Roman"
        hrun.font.size = Pt(8.0)
        hrun.italic = True
        hrun.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
        _set_paragraph_bottom_border(hp, "CBD5E1", "4")

        ftr = sec0.footer
        fp = ftr.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _add_page_number_field(fp)

        self.in_two_col = False

    def switch_columns(self, num_cols: int) -> None:
        if (num_cols == 2 and self.in_two_col) or (num_cols == 1 and not self.in_two_col):
            return
        sec = self.doc.add_section(WD_SECTION.CONTINUOUS)
        _configure_a4_margins(sec)
        _set_section_columns(sec, num_cols)
        self.in_two_col = (num_cols == 2)

    def add_revision_banner(self, banner_text: str | None = None) -> None:
        if not self.highlight_mode:
            return
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(
            banner_text
            or (
                "HIGHLIGHTED REVISION COPY (TRACKED REVISIONS): Yellow-highlighted passages and bracketed blue tags "
                "(e.g., [Rev. #1]) mark all substantive additions, empirical re-evaluations, methodological clarifications, "
                "and visual/editorial corrections addressing Reviewer Comments #0–#12 and the SINTA 2 English journal "
                "and >=30-reference requirements. A clean publication-ready copy is provided separately."
            )
        )
        r.font.size = Pt(8.5)
        r.bold = True
        r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        _apply_run_highlight(r, "yellow")

    def add_title_block(
        self, title: str, authors: list[tuple[str, str]], affiliation: str, emails: str, abstract: str, keywords: str,
        abstract_rev_tag: str | None = None,
        abstract_label: str = "Abstract—",
        keywords_label: str = "Keywords—",
        secondary_abstract: tuple[str, str, str, str] | None = None,
    ) -> None:
        p_t = self.doc.add_paragraph()
        p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_t.paragraph_format.space_before = Pt(2)
        p_t.paragraph_format.space_after = Pt(6)
        rt = p_t.add_run(title)
        rt.font.size = Pt(15.0)
        rt.bold = True

        p_a = self.doc.add_paragraph()
        p_a.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_a.paragraph_format.space_after = Pt(2)
        for idx, (name, sup) in enumerate(authors):
            if idx > 0:
                p_a.add_run(", ")
            rn = p_a.add_run(name)
            rn.font.size = Pt(10.5)
            rn.bold = True
            rs = p_a.add_run(sup)
            rs.font.size = Pt(7.5)
            rs.font.superscript = True

        p_aff = self.doc.add_paragraph()
        p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_aff.paragraph_format.space_after = Pt(1)
        raff = p_aff.add_run(affiliation)
        raff.font.size = Pt(8.5)
        raff.italic = True

        p_em = self.doc.add_paragraph()
        p_em.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_em.paragraph_format.space_after = Pt(8)
        rem = p_em.add_run(emails)
        rem.font.size = Pt(8.5)
        rem.italic = True

        # Primary Abstract block
        p_abs = self.doc.add_paragraph()
        p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_abs.paragraph_format.space_before = Pt(4)
        p_abs.paragraph_format.space_after = Pt(3)
        _set_paragraph_top_border(p_abs, "1E293B", "8")
        rl = p_abs.add_run(abstract_label)
        rl.bold = True
        rl.italic = True
        rl.font.size = Pt(9.0)
        if self.highlight_mode and abstract_rev_tag:
            rtag = p_abs.add_run(f"[{abstract_rev_tag}] ")
            rtag.bold = True
            rtag.font.size = Pt(8.5)
            rtag.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
        ra = p_abs.add_run(abstract)
        ra.font.size = Pt(9.0)
        if self.highlight_mode and abstract_rev_tag:
            _apply_run_highlight(ra, "yellow")

        p_kw = self.doc.add_paragraph()
        p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_kw.paragraph_format.space_after = Pt(4 if secondary_abstract else 8)
        if not secondary_abstract:
            _set_paragraph_bottom_border(p_kw, "1E293B", "8")
        rkl = p_kw.add_run(keywords_label)
        rkl.bold = True
        rkl.italic = True
        rkl.font.size = Pt(9.0)
        rk = p_kw.add_run(keywords)
        rk.italic = True
        rk.font.size = Pt(9.0)

        if secondary_abstract:
            sec_albl, sec_abs, sec_klbl, sec_kw = secondary_abstract
            p_sa = self.doc.add_paragraph()
            p_sa.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p_sa.paragraph_format.space_before = Pt(2)
            p_sa.paragraph_format.space_after = Pt(2)
            rsl = p_sa.add_run(sec_albl)
            rsl.bold = True
            rsl.italic = True
            rsl.font.size = Pt(8.8)
            rsa = p_sa.add_run(sec_abs)
            rsa.italic = True
            rsa.font.size = Pt(8.8)

            p_sk = self.doc.add_paragraph()
            p_sk.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p_sk.paragraph_format.space_after = Pt(8)
            _set_paragraph_bottom_border(p_sk, "1E293B", "8")
            rskl = p_sk.add_run(sec_klbl)
            rskl.bold = True
            rskl.italic = True
            rskl.font.size = Pt(8.8)
            rsk = p_sk.add_run(sec_kw)
            rsk.italic = True
            rsk.font.size = Pt(8.8)

    def add_section_heading(self, text: str) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text.upper())
        r.bold = True
        r.font.size = Pt(10.0)
        r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    def add_subsection_heading(self, text: str) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.bold = True
        r.italic = True
        r.font.size = Pt(9.5)

    def add_body_paragraph(
        self, text: str, *, rev_tag: str | None = None, indent: bool = True, italic: bool = False
    ) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if indent:
            p.paragraph_format.first_line_indent = Cm(0.4)
        p.paragraph_format.space_after = Pt(3.5)
        if self.highlight_mode and rev_tag:
            rtag = p.add_run(f"[{rev_tag}] ")
            rtag.bold = True
            rtag.font.size = Pt(8.5)
            rtag.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
        r = p.add_run(text)
        r.font.size = Pt(9.5)
        r.italic = italic
        if self.highlight_mode and rev_tag:
            _apply_run_highlight(r, "yellow")

    def add_equation(self, eq_text: str, eq_num: str, *, rev_tag: str | None = None) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        if self.highlight_mode and rev_tag:
            rtag = p.add_run(f"[{rev_tag}] ")
            rtag.bold = True
            rtag.font.size = Pt(8.0)
            rtag.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
        r = p.add_run(f"{eq_text}    ({eq_num})")
        r.font.name = "Cambria Math"
        r.font.size = Pt(9.0)
        if self.highlight_mode and rev_tag:
            _apply_run_highlight(r, "yellow")

    def add_full_width_table(
        self,
        caption: str,
        headers: list[str],
        rows: list[list[str]],
        col_widths_cm: list[float],
        *,
        footnote: str | None = None,
        font_size_pt: float = 7.8,
        rev_tag: str | None = None,
        align_cols: list[str] | None = None,
        bold_row_indices: set[int] | None = None,
    ) -> None:
        """Render a full-width 1-column table guaranteed intact on one page (fixes Comment #11)."""
        was_two_col = self.in_two_col
        if was_two_col:
            self.switch_columns(1)

        p_cap = self.doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_cap.paragraph_format.space_before = Pt(5)
        p_cap.paragraph_format.space_after = Pt(2)
        p_cap.paragraph_format.keep_with_next = True
        if self.highlight_mode and rev_tag:
            rtag = p_cap.add_run(f"[{rev_tag}] ")
            rtag.bold = True
            rtag.font.size = Pt(8.0)
            rtag.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
        rc = p_cap.add_run(caption)
        rc.bold = True
        rc.font.size = Pt(8.5)
        if self.highlight_mode and rev_tag:
            _apply_run_highlight(rc, "yellow")

        tbl = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        _set_fixed_table_layout(tbl, col_widths_cm)
        _set_ieee_table_borders(tbl)

        # Header row
        hdr_row = tbl.rows[0]
        _set_row_cant_split(hdr_row)
        _set_row_header(hdr_row)
        for ci, htext in enumerate(headers):
            cell = hdr_row.cells[ci]
            cell.width = Cm(col_widths_cm[ci])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_shading(cell, "E2E8F0")
            _set_cell_margins(cell, 45, 45, 50, 50)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(htext)
            r.bold = True
            r.font.size = Pt(font_size_pt)

        # Data rows
        bold_rows = bold_row_indices or set()
        for ri, rdata in enumerate(rows):
            row = tbl.rows[ri + 1]
            _set_row_cant_split(row)
            is_last = (ri == len(rows) - 1)
            bg = "F8FAFC" if ri % 2 == 1 else None
            if ri in bold_rows:
                bg = "EFF6FF"
            for ci, val in enumerate(rdata):
                cell = row.cells[ci]
                cell.width = Cm(col_widths_cm[ci])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                if bg:
                    _set_cell_shading(cell, bg)
                _set_cell_margins(cell, 35, 35, 50, 50)
                p = cell.paragraphs[0]
                if align_cols and ci < len(align_cols):
                    p.alignment = {
                        "L": WD_ALIGN_PARAGRAPH.LEFT,
                        "C": WD_ALIGN_PARAGRAPH.CENTER,
                        "R": WD_ALIGN_PARAGRAPH.RIGHT,
                    }[align_cols[ci]]
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci <= 1 else WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                if not is_last:
                    p.paragraph_format.keep_with_next = True
                r = p.add_run(str(val))
                r.font.size = Pt(font_size_pt)
                if ri in bold_rows:
                    r.bold = True

        if footnote:
            p_fn = self.doc.add_paragraph()
            p_fn.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p_fn.paragraph_format.space_before = Pt(2)
            p_fn.paragraph_format.space_after = Pt(5)
            rf = p_fn.add_run(footnote)
            rf.italic = True
            rf.font.size = Pt(7.6)
            rf.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

        if was_two_col:
            self.switch_columns(2)

    def add_full_width_figure(
        self, img_path: Path, caption: str, width_cm: float = 17.2, *, rev_tag: str | None = None
    ) -> None:
        was_two_col = self.in_two_col
        if was_two_col:
            self.switch_columns(1)

        p_img = self.doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(4)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.paragraph_format.keep_with_next = True
        p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))

        p_cap = self.doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_cap.paragraph_format.space_after = Pt(6)
        if self.highlight_mode and rev_tag:
            rtag = p_cap.add_run(f"[{rev_tag}] ")
            rtag.bold = True
            rtag.font.size = Pt(8.0)
            rtag.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
        rc = p_cap.add_run(caption)
        rc.font.size = Pt(8.2)
        rc.italic = True
        if self.highlight_mode and rev_tag:
            _apply_run_highlight(rc, "yellow")

        if was_two_col:
            self.switch_columns(2)

    def add_reference_entry(self, parts: list[tuple[str, bool]]) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(0.55)
        p.paragraph_format.first_line_indent = Cm(-0.55)
        p.paragraph_format.space_after = Pt(2.0)
        p.paragraph_format.line_spacing = 1.02
        for txt, is_ital in parts:
            r = p.add_run(txt)
            r.font.size = Pt(8.0)
            r.italic = is_ital

    def save(self, out_path: Path) -> None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(str(out_path))
