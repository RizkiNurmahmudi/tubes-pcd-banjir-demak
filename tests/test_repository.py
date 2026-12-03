"""Unit tests untuk memverifikasi integritas data, pemetaan K1–K9, peta Folium, dan AppTest."""

from __future__ import annotations

from pathlib import Path
import unittest
from unittest.mock import patch

from src.config.constants import (
    FACTORIAL_CODE_MAP,
    LEE_FILTER_LABEL,
    MAP_LAYER_SPECS,
    MORPHOLOGY_OPTIONS,
    SPECKLE_OPTIONS,
)
from src.data.repository import (
    K1_K9_COLUMN_NAMES,
    build_enl_dataframe,
    build_k1_k9_dataframe,
    build_otsu_dataframe,
    get_config_metrics,
    get_enl_for_filter,
    get_otsu_for_filter,
    load_experiment_data,
    resolve_config_code,
)
from src.ui.map_view import build_gee_folium_map


class RepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = load_experiment_data()

    def test_factorial_mapping_covers_all_9_combinations(self) -> None:
        self.assertEqual(len(FACTORIAL_CODE_MAP), 9)
        codes = {
            resolve_config_code(sp, mo)
            for sp in SPECKLE_OPTIONS
            for mo in MORPHOLOGY_OPTIONS
        }
        self.assertEqual(codes, {f"K{i}" for i in range(1, 10)})
        self.assertEqual(
            resolve_config_code("Tanpa Filter (Raw GRD)", "Tanpa Morfologi"), "K1"
        )
        self.assertEqual(
            resolve_config_code(
                "Tanpa Filter (Raw GRD)", "Morphological Closing (3x3)"
            ),
            "K3",
        )
        self.assertEqual(
            resolve_config_code("Median Filter (5x5)", "Morphological Opening (3x3)"),
            "K5",
        )
        self.assertEqual(
            resolve_config_code(LEE_FILTER_LABEL, "Morphological Closing (3x3)"),
            "K9",
        )

    def test_k1_k9_dataframe_schema(self) -> None:
        df = build_k1_k9_dataframe(self.data)
        self.assertEqual(len(df), 9)
        self.assertEqual(tuple(df.columns), K1_K9_COLUMN_NAMES)

        k1 = get_config_metrics(self.data, "K1")
        self.assertIsNotNone(k1)
        self.assertIsNotNone(k1["f1_score"])

        k3 = get_config_metrics(self.data, "K3")
        self.assertIsNotNone(k3)
        self.assertAlmostEqual(k3["f1_score"], 0.605, places=3)
        self.assertAlmostEqual(k3["iou"], 0.433, places=3)

    def test_enl_and_otsu_dataframes(self) -> None:
        enl_df = build_enl_dataframe(self.data)
        otsu_df = build_otsu_dataframe(self.data)
        self.assertEqual(len(enl_df), 3)
        self.assertEqual(len(otsu_df), 3)
        for sp in SPECKLE_OPTIONS:
            self.assertIsNotNone(get_enl_for_filter(self.data, sp))
            self.assertIsNotNone(get_otsu_for_filter(self.data, sp))

    def test_map_layer_specs_and_folium_builder(self) -> None:
        self.assertIn("enl_zone", MAP_LAYER_SPECS)
        self.assertIn("s1_raw", MAP_LAYER_SPECS)
        self.assertIn("ref_mndwi", MAP_LAYER_SPECS)
        for i in range(1, 10):
            self.assertIn(f"K{i}", MAP_LAYER_SPECS)
        for code in ("K1", "K3", "K5", "K9"):
            self.assertIn(f"err_{code}", MAP_LAYER_SPECS)

        fmap = build_gee_folium_map(
            layer_keys=["ref_mndwi", "K9"],
            tile_urls={"K9": "https://example.com/{z}/{x}/{y}"},
        )
        self.assertIsNotNone(fmap)


class StreamlitAppSmokeTest(unittest.TestCase):
    def test_app_renders_and_updates_active_config(self) -> None:
        from streamlit.testing.v1 import AppTest

        app_path = Path(__file__).resolve().parents[1] / "app.py"
        # Jalankan smoke test UI secara offline agar tidak menunggu komputasi live GEE
        with (
            patch(
                "src.gee.pipeline.check_gee_credentials_available",
                return_value=False,
            ),
            patch(
                "src.gee.pipeline.initialize_gee",
                return_value=(False, "Offline smoke test"),
            ),
        ):
            at = AppTest.from_file(str(app_path))
            at.run(timeout=30)
            self.assertFalse(at.exception)

            # Default: Lee Adaptif (pendekatan Refined Lee) (5x5) + Morphological Closing (3x3) -> K9
            self.assertEqual(at.metric[0].value, "K9")

            # Ganti ke Tanpa Filter (Raw GRD) + Morphological Closing (3x3) -> K3
            at.sidebar.radio(key="radio_speckle_filter").set_value(
                "Tanpa Filter (Raw GRD)"
            )
            at.run(timeout=30)
            self.assertFalse(at.exception)
            self.assertEqual(at.metric[0].value, "K3")


if __name__ == "__main__":
    unittest.main()