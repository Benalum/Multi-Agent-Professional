import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from map_core.profession_discovery import discover, load_taxonomy, main

ROOT = Path(__file__).resolve().parents[1]/'examples'


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.nodes=load_taxonomy(ROOT/'profession_taxonomy.json')

    def test_psychology_hierarchy(self):
        r=discover('Explain classical conditioning',self.nodes,['chemistry','mathematics'])
        self.assertEqual(r['required'],['behavioral_sciences','psychology','behavioral_psychology'])
        self.assertEqual([x['id'] for x in r['requested']],r['required'])
        self.assertEqual(r['requested'][-1]['source_candidates'],['classical_conditioning','operant_conditioning'])
        self.assertFalse(r['training_authorized'])

    def test_broad(self):
        r=discover('Explain psychology',self.nodes,[])
        self.assertIn('cognitive_psychology',r['optional_specialties'])
        self.assertNotIn('cognitive_psychology',r['required'])

    def test_multiple_parents(self):
        r=discover('Explain biochemistry and enzyme kinetics',self.nodes,['chemistry'])
        self.assertEqual(r['required'],['natural_sciences','biology','chemistry','biochemistry'])
        self.assertNotIn('chemistry',[x['id'] for x in r['requested']])

    def test_registered_and_unknown(self):
        r=discover('density',self.nodes,['natural_sciences','chemistry'])
        self.assertEqual(r['status'],'registered')
        self.assertFalse(r['competency_verified'])
        self.assertEqual(discover('Who wrote Hamlet?',self.nodes,[])['status'],'taxonomy_gap')
        self.assertEqual(discover('reinforcements',self.nodes,[])['matched'],[])

    def test_budget(self):
        r=discover('classical conditioning',self.nodes,[],1)
        self.assertEqual(r['status'],'budget_exceeded')
        self.assertEqual(r['deferred'],['psychology','behavioral_psychology'])
        for q,n in [('',12),('x',0),('x',True)]:
            with self.assertRaises(ValueError): discover(q,self.nodes,[],n)
        with self.assertRaises(ValueError): discover('x',self.nodes,['BAD'])

    def test_invalid_taxonomy(self):
        data=json.loads((ROOT/'profession_taxonomy.json').read_text())
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.json'
            for records in ([],[{}],[data[0],data[0]],[dict(data[0],parents=['formal_sciences'])],[dict(data[0],parents=['missing'])],[dict(data[0],sources=['BAD'])],[dict(data[0],terms=['!'])]):
                p.write_text(json.dumps(records))
                with self.assertRaises(ValueError): load_taxonomy(p)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'proposal.json'
            with patch('sys.argv',['discovery','--question','classical conditioning','--taxonomy',str(ROOT/'profession_taxonomy.json'),'--config',str(ROOT/'professions.json'),'--output',str(out)]),contextlib.redirect_stdout(io.StringIO()):
                main()
                with self.assertRaises(FileExistsError): main()
            r=json.loads(out.read_text())
            self.assertEqual(r['status'],'expansion_required')
            self.assertNotIn('question',r)
