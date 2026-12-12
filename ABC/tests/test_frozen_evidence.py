from pathlib import Path
import csv
import json
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from workflow import fasta,workspace_path


class FrozenEvidenceTests(unittest.TestCase):
    def test_wheat_three_objects_are_distinct(self):
        q=fasta(ROOT/'data/inputs/satellite_queries.fna')
        self.assertEqual(len(q['Aes_pBs301_clone']),1087)
        self.assertEqual(len(q['Aes_pBs301_repeat']),305)
        self.assertEqual(len(q['Wheat_AB088402']),301)
        self.assertEqual(q['Wheat_AB088402'],q['Aes_pBs301_clone'][782:1083])

    def test_positive_control_not_counted_as_biological_query(self):
        data=json.loads((ROOT/'results/reference/satellite_search_summary.json').read_text(encoding='utf8'))
        biological=[x for x in data if not x['query'].startswith('Technical_')]
        control=[x for x in data if x['query'].startswith('Technical_')]
        self.assertEqual(len(biological),13)
        self.assertTrue(all(x['blastx_subjects_seg_on']==0 for x in biological))
        self.assertEqual(len(control),1)
        self.assertGreater(control[0]['blastx_subjects_seg_on'],0)

    def test_bootstrap_and_matrix_dimensions(self):
        for name,n,L in [('histones',66,90),('RT',45,274),('plant_CENH3',27,111),('histones_unique_HFD',53,90)]:
            t=ROOT/'results/reference/trees'
            matrix=t/(name+'.trim.faa' if name!='histones_unique_HFD' else name+'.faa')
            rows=fasta(matrix)
            self.assertEqual(len(rows),n)
            self.assertEqual({len(x) for x in rows.values()},{L})
            self.assertEqual((t/(name+'.ufboot')).read_text().count(';'),1000)

    def test_do_not_run_inside_frozen_data(self):
        for folder in ['data','data/inputs','results/reference','scripts','metadata']:
            with self.assertRaises(ValueError):workspace_path(folder)

    def test_project_numbers_are_not_invented(self):
        with (ROOT/'metadata/projects.tsv').open(encoding='utf8') as stream:
            rows=list(csv.DictReader(stream,delimiter='\t'))
        for x in rows:
            if not x['bioproject']:
                self.assertTrue(x['status'].startswith('not_reported'))
            else:
                self.assertTrue(all(i.startswith('PRJ') for i in x['bioproject'].split(';')))

    def test_extended_set_has_no_viral_histones(self):
        path=ROOT/'data/expansion_v2/histones_expanded_manifest.json'
        if not path.exists():self.skipTest('Extension not yet frozen')
        rows=json.loads(path.read_text(encoding='utf8'))
        self.assertTrue(all(x['kind'] in ['CENH3','H3'] for x in rows))
        self.assertFalse(any(x['group']=='Retrovirus' for x in rows))
        self.assertFalse(any('methyltransferase' in x['description'].lower() for x in rows))
        cme=next(x for x in rows if x['id']=='Cme_CENH3')
        self.assertIn('CME099C',cme['annotation_basis'])

    def test_domain_coordinates_recover_exact_input(self):
        folder=ROOT/'data/expansion_v2'
        sources=json.loads((folder/'pol_selection.json').read_text(encoding='utf8'))
        full={x['accession']:x['sequence'] for target in sources for x in target['included']}
        domains=json.loads((folder/'RT_expanded_manifest.json').read_text(encoding='utf8'))
        for row in domains:
            if 'coordinates_aa_1based' in row:
                start,end=row['coordinates_aa_1based']
                self.assertEqual(row['sequence'],full[row['accession']][start-1:end])
        self.assertEqual(sum(x['group']=='Retrovirus' for x in domains),5)
        self.assertEqual(len(domains),56)

    def test_extension_missingness_and_bootstraps(self):
        rows=json.loads((ROOT/'data/expansion_v2/histones_expanded_manifest.json').read_text(encoding='utf8'))
        self.assertEqual(len(rows),79)
        self.assertEqual(sum(x['kind']=='CENH3' for x in rows),43)
        self.assertEqual(sum(x['kind']=='H3' for x in rows),36)
        for prefix in ['Vca_','Cva_','Ptr_']:
            self.assertFalse(any(x['id'].startswith(prefix) and x['kind']=='CENH3' for x in rows))
        for name in ['histones_expanded','RT_expanded','RT_cellular']:
            self.assertEqual((ROOT/'results/expansion_v2'/(name+'.ufboot')).read_text().count(';'),1000)

    def test_notepad_and_mega_exports_preserve_inputs(self):
        for entry in json.loads((ROOT/'mega/export_manifest.json').read_text(encoding='utf8')):
            if entry['kind'].startswith('raw_'):
                self.assertEqual((ROOT/entry['file']).read_bytes(),(ROOT/entry['source']).read_bytes())
        for name,n,sites in [('histones_expanded',79,89),('RT_expanded',56,151),('wheat_family_7',7,195)]:
            lines=(ROOT/'mega/02_alignments'/(name+'.meg')).read_text().splitlines()
            self.assertTrue(lines[0].upper()=='#MEGA')
            self.assertEqual(sum(x.startswith('#') for x in lines)-1,n)
            seqs=[x for x in lines if x and not x.startswith(('#','!'))]
            self.assertEqual({len(x) for x in seqs},{sites})

    def test_megacc_completed_three_real_analyses(self):
        folder=ROOT/'mega/04_MEGACC_results'
        jobs=json.loads((folder/'run_manifest.json').read_text(encoding='utf8'))
        self.assertEqual(len(jobs),3)
        self.assertTrue(all(x['status']=='PASS' and x['returncode']==0 for x in jobs))
        for x in jobs:
            summary=(folder/(x['name']+'_NJ_MEGA12_summary.txt')).read_text(encoding='utf8')
            self.assertIn('Bootstrap Replicates',summary)
            self.assertNotIn('\tError:',summary)
            self.assertTrue((folder/(x['name']+'_NJ_MEGA12.nwk')).is_file())


if __name__=='__main__':unittest.main()
