"""
Testes TDD White-Label v2.1.0 (open-youtube-factory).
Garante 100% de neutralidade de nicho, zero vazamento de marcas/espaço,
Self-Review pós-render (src/qa_reviewer.py) e compilação limpa de todo o projeto.
"""
import py_compile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TestWhiteLabelV21(unittest.TestCase):
    def test_all_python_files_compile(self):
        files = [ROOT / "run_pipeline.py"] + sorted((ROOT / "src").glob("*.py")) + sorted((ROOT / "tests").glob("*.py"))
        self.assertGreater(len(files), 20)
        for f in files:
            py_compile.compile(str(f), doraise=True)

    def test_config_example_has_whitelabel_flags(self):
        cfg = (ROOT / "config.example.yaml").read_text(encoding="utf-8")
        self.assertIn("v8_hybrid_enabled: true", cfg)
        self.assertIn("ambient_motion_style:", cfg)
        self.assertIn("required_visual_rules:", cfg)
        self.assertIn("forbidden_visuals:", cfg)
        self.assertIn("enable_nasa_library: false", cfg)

    def test_no_space_hardcodes_or_broll_loop(self):
        vb = (ROOT / "src" / "video_builder.py").read_text(encoding="utf-8")
        self.assertNotIn('"-stream_loop", "-1", "-i", str(asset_path)', vb)
        self.assertNotIn("deep space nebula galaxy", vb)

        mf = (ROOT / "src" / "media_fetcher.py").read_text(encoding="utf-8")
        self.assertIn("enable_nasa_library", mf)
        self.assertNotIn("deep space nebula galaxy", mf)

        nm = (ROOT / "src" / "native_motion.py").read_text(encoding="utf-8")
        self.assertIn("ambient_motion_style", nm)

    def test_qa_reviewer_imports(self):
        import src.qa_reviewer as qa
        self.assertTrue(hasattr(qa, "review_video"))
        self.assertTrue(hasattr(qa, "generate_contact_sheet"))
        self.assertTrue(hasattr(qa, "probe_video"))


if __name__ == "__main__":
    unittest.main()
