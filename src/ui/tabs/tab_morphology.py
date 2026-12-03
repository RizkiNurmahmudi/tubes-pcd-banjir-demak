"""Tab Morfologi: Pengaruh Opening & Closing 3×3 terhadap akurasi dan konektivitas."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from src.data.repository import format_decimal_id


def render_tab_morphology(data: dict[str, Any]) -> None:
    """Merender Tab Morfologi secara ringkas dan berbasis data."""
    st.subheader("Pengaruh Operasi Morfologi (SE 3×3)")

    col_open, col_close = st.columns(2, gap="medium")
    with col_open:
        st.markdown("#### Morphological Opening (Erosi → Dilasi)")
        st.caption(
            "Menghapus bintik false positive kecil di daratan, tetapi mengikis tepi "
            "genangan dan memutus koridor banjir sempit (mis. Jalan Nasional Pantura)."
        )
    with col_close:
        st.markdown("#### Morphological Closing (Dilasi → Erosi)")
        st.caption(
            "Menutup lubang speckle di tengah genangan dan menyambungkan kembali "
            "celah sempit pada koridor banjir sehingga konektivitas spasial terjaga."
        )

    st.divider()
    st.subheader("Ringkasan Matriks Per Filter & Morfologi")

    rows = data.get("k1_k9_metrics", [])
    summary_rows = []
    for row in rows:
        summary_rows.append(
            {
                "Kode": row["code"],
                "Filter Speckle": row["filter_speckle"],
                "Operasi Morfologi": row["morphology"],
                "F1-Score": (
                    "—"
                    if row.get("f1_score") is None
                    else format_decimal_id(row["f1_score"], 3)
                ),
                "IoU": (
                    "—" if row.get("iou") is None else format_decimal_id(row["iou"], 3)
                ),
                "Komponen Terpisah": (
                    "—"
                    if row.get("connected_components") is None
                    else f"{int(row['connected_components']):,}".replace(",", ".")
                ),
                "Karakteristik Spasial": row.get("note", ""),
            }
        )

    st.dataframe(pd.DataFrame(summary_rows), width="stretch", hide_index=True)
