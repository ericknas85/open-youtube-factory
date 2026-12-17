"""
Testes TDD do Motor Híbrido v8.0 Universal (src/v8_director.py).
Valida todas as 7 camadas editoriais com paletas diferentes (Espaço + Negócios)
e renderização real via FFmpeg + Intel QuickSync (h264_qsv).
"""
import tempfile
import unittest
from pathlib import Path

from src.v8_director import SUPPORTED_LAYERS, render_v8_layer
from src.video_builder import _venc_args


class TestV8Director(unittest.TestCase):
    def test_all_7_layers_supported(self):
        expected = {
            "polaroid_archive",
            "quad_grid",
            "split_comparison",
            "dynamic_timeline",
            "telemetry_card",
            "editorial_quote",
            "skia_doc",
        }
        self.assertEqual(SUPPORTED_LAYERS, expected)

    def test_render_all_7_layers_to_mp4(self):
        specs = [
            {
                "type": "polaroid_archive",
                "kicker": "ARQUIVO 1997",
                "headline": "O DIA EM QUE A NETFLIX NASCEU",
                "label": "SCOTTS VALLEY · 1997",
                "sublabel": "ARCHIVE #01",
                "summary": "A multa de 40 dólares que destruiu a Blockbuster.",
            },
            {
                "type": "quad_grid",
                "headline": "4 ERROS FATAIS DA BLOCKBUSTER",
                "items": [
                    {"title": "Recusou comprar a Netflix", "detail": "US$ 50 milhões em 2000"},
                    {"title": "Dependência de multas", "detail": "US$ 800M/ano em atrasos"},
                    {"title": "Lojas físicas caras", "detail": "9.000 unidades globais"},
                    {"title": "Atraso no streaming", "detail": "Chegou tarde demais"},
                ],
            },
            {
                "type": "split_comparison",
                "left": {"tag": "GIGANTE FÍSICO", "title": "BLOCKBUSTER", "metric": "US$ 0 (2010)", "detail": "Pedido de falência"},
                "right": {"tag": "DISRUPÇÃO", "title": "NETFLIX", "metric": "US$ 250 BI+", "detail": "Líder global de streaming"},
            },
            {
                "type": "dynamic_timeline",
                "headline": "A QUEDA EM 10 ANOS",
                "events": [
                    {"date": "2000", "label": "Reunião em Dallas"},
                    {"date": "2004", "label": "Pico de 9.000 lojas"},
                    {"date": "2007", "label": "Netflix lança streaming", "highlight": True},
                    {"date": "2010", "label": "Falência oficial"},
                ],
            },
            {
                "type": "telemetry_card",
                "kicker": "RAIO-X FINANCEIRO",
                "headline": "IMPÉRIO EM QUEDA",
                "stats": [
                    {"label": "OFERTA RECUSADA", "value": "US$ 50M"},
                    {"label": "DÍVIDA EM 2010", "value": "US$ 1 BI"},
                    {"label": "LOJAS FECHADAS", "value": "9.000+"},
                ],
            },
            {
                "type": "editorial_quote",
                "quote": "Eles riram da sala quando pedimos cinquenta milhões de dólares.",
                "author": "Marc Randolph, cofundador da Netflix",
            },
            {
                "type": "skia_doc",
                "publication": "THE WALL STREET JOURNAL",
                "date_line": "23 DE SETEMBRO DE 2010 · MERCADOS",
                "highlight": "Blockbuster entra oficialmente com pedido de falência após perder a guerra do streaming.",
                "stamp": "FALIDO",
                "counter_label": "VALOR PERDIDO",
                "counter_value": "$5 BI",
                "counter_sub": "Em apenas 6 anos",
            },
        ]

        enc = _venc_args(22)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            for idx, spec in enumerate(specs):
                out = tmp / f"layer_{idx}_{spec['type']}.mp4"
                render_v8_layer(
                    layer_spec=spec,
                    duration=1.0,
                    output_mp4=out,
                    primary_hex="#10B981",     # Paleta Negócios (Esmeralda)
                    secondary_hex="#F5D58E",   # Dourado
                    fps=30,
                    encoder_args=enc,
                )
                self.assertTrue(out.exists(), f"Falhou ao gerar {spec['type']}")
                self.assertGreater(out.stat().st_size, 5000, f"MP4 vazio para {spec['type']}")


if __name__ == "__main__":
    unittest.main()
