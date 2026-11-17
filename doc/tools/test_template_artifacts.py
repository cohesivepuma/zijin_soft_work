"""Regression checks: python3 -m unittest discover -s doc/tools -p 'test_template_artifacts.py'."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

from PIL import Image

SCRIPT = Path(__file__).with_name('build_template_package_artifacts.py')
spec = importlib.util.spec_from_file_location('artifacts', SCRIPT)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class TemplateArtifactsTest(unittest.TestCase):
    def test_source_semantics(self):
        directives, uses, registered, _ = build.collect()
        self.assertEqual({k: len(v) for k, v in directives.items()},
                         {'extends': 12, 'include': 10, 'load': 67})
        edges = build.package_edges(directives, uses, registered)
        mapping = {(e['source'], e['target'], e['kind']): e for e in edges}
        comment_load = mapping['comments', 'blogtags', 'load']
        self.assertEqual(len(comment_load['evidence']), 5)
        for filename in ('comment_list', 'comment_list_modern', 'comment_item',
                         'comment_item_modern', 'comment_item_tree'):
            self.assertTrue(any(filename+'.html:' in ref for ref in comment_load['evidence']))
        self.assertIn(('share', 'blogtags', 'load'), mapping)
        self.assertIn(('blogparts', 'blogtags', 'load'), mapping)
        self.assertIn(('comments', 'comments', 'include'), mapping)
        self.assertNotIn(('commentstags', 'comments', 'render'), mapping)
        self.assertFalse(any(e['source'] == 'vitetags' and e['kind'] == 'render' for e in edges))
        self.assertEqual(len(mapping), 21)

    def test_checked_in_formats_agree(self):
        doc = build.DOC
        xml = ET.parse(doc / 'DjangoBlog-template-packages.drawio')
        model = json.loads(xml.getroot().get('analysis'))
        svg = ET.parse(doc / 'DjangoBlog-template-packages.svg')
        ns = {'s': 'http://www.w3.org/2000/svg'}
        self.assertEqual(model, json.loads(svg.find('s:metadata', ns).text))
        with Image.open(doc / 'DjangoBlog-template-packages.png') as im:
            self.assertEqual(im.size, (2300, 1910))
            self.assertEqual(model, json.loads(im.info['analysis']))
            im.verify()
        md = (doc / 'DjangoBlog-template-relations.md').read_text()
        self.assertIn(model['provenance']['head'], md)
        self.assertIn(model['provenance']['input_sha256'], md)
        cells = {c.get('id'): c for c in xml.findall('.//mxCell')}
        paths = {g.get('id'): g for g in svg.findall('s:g', ns)}
        for edge in model['edges']:
            id_ = edge['id']
            self.assertEqual(cells[id_].get('source'), id_+'-source')
            self.assertEqual(cells[id_].get('target'), id_+'-target')
            self.assertEqual(cells[id_+'-source'].get('value'), build.NAMES[edge['source']])
            self.assertEqual(cells[id_+'-target'].get('value'), build.NAMES[edge['target']])
            self.assertIn('<<'+edge['kind']+'>>', cells[id_].get('value'))
            self.assertEqual(paths[id_].get('data-source'), edge['source'])
            self.assertEqual(paths[id_].get('data-target'), edge['target'])
            self.assertEqual(paths[id_].get('data-kind'), edge['kind'])
            self.assertIn(f"| {id_} | `{build.NAMES[edge['source']]}` | `«{edge['kind']}»` | `{build.NAMES[edge['target']]}` |", md)
        self.assertEqual(len(xml.findall('.//mxCell[@edge="1"]')), len(model['edges']))

    def test_no_remote_stale_ref_and_dirty_inputs(self):
        with tempfile.TemporaryDirectory(prefix='template-artifacts-') as temp:
            checkout = Path(temp) / 'repo'
            def run(*args):
                return subprocess.check_output(args, cwd=checkout, text=True, stderr=subprocess.PIPE).strip()
            subprocess.run(['git', 'clone', '--quiet', '--no-hardlinks', str(build.REPO), str(checkout)], check=True)
            run('git', 'remote', 'remove', 'origin')
            self.assertEqual(run('git', 'remote'), '')
            shutil.copy2(SCRIPT, checkout / SCRIPT.relative_to(build.REPO))
            def generate():
                run('python3', str(SCRIPT.relative_to(build.REPO)))
                root = ET.parse(checkout / 'doc/DjangoBlog-template-packages.drawio').getroot()
                return json.loads(root.get('analysis'))['provenance']
            clean = generate()
            self.assertEqual(clean['head'], run('git', 'rev-parse', 'HEAD'))
            self.assertEqual(clean['modified_inputs'], [])
            self.assertEqual(clean['input_sha256'], build.source_version()['input_sha256'])
            outputs = sorted((checkout / 'doc').glob('DjangoBlog-template-*'))
            before = {p.name: p.read_bytes() for p in outputs}
            self.assertEqual(clean, generate())
            self.assertEqual(before, {p.name: p.read_bytes() for p in outputs})
            # A stale remote-tracking ref must not relabel the checked-out input.
            run('git', 'update-ref', 'refs/remotes/origin/develop', 'HEAD~1')
            self.assertEqual(clean, generate())
            relative = 'src/DjangoBlog/templates/comments/tags/comment_list_modern.html'
            path = checkout / relative
            path.write_text(path.read_text()+'\n<!-- regression probe -->\n')
            dirty = generate()
            self.assertEqual(dirty['head'], clean['head'])
            self.assertNotEqual(dirty['input_sha256'], clean['input_sha256'])
            self.assertEqual(dirty['modified_inputs'], [relative])


if __name__ == '__main__':
    unittest.main()
