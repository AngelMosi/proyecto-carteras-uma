"""Pruebas pequeñas sin dependencias de los notebooks ni datos reales."""
import json
import tempfile
import unittest
from pathlib import Path
from generar_dashboard import generar, read_snapshot, as_js

class DashboardTest(unittest.TestCase):
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'index.html'
            generar(Path(tmp),f,True)
            s=f.read_text(encoding='utf-8')
            self.assertIn('Instantánea aprobada',s)
            self.assertNotIn('__DATOS__',s)
            self.assertNotIn('__CNSF_ANUAL__',s)
            self.assertIn('function exportView()',s)
            self.assertIn('function resetAll()',s)

    def test_snapshot_structure(self):
        d,a=read_snapshot()
        self.assertEqual(len(d['metricas']),5)
        self.assertEqual(len(d['costos']),6)
        self.assertEqual(len(a),10)
        self.assertEqual(d['meta']['modelo'],'XGBoost')

    def test_missing_data_preserves_existing_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'index.html';f.write_text('versión previa')
            with self.assertRaises((ValueError,FileNotFoundError)):
                generar(Path(tmp),f)
            self.assertEqual(f.read_text(),'versión previa')

    def test_script_json_escape(self):
        text=as_js({'nombre':'</script>'})
        self.assertNotIn('</script>',text)
        self.assertEqual(json.loads(text)['nombre'],'</script>')

if __name__=='__main__': unittest.main()
