import tempfile,unittest
from unittest.mock import patch
from pathlib import Path
import corpora as c
from nirvana import card,key
class CorpusTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher=patch.object(c,'ROOT',Path(tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        for n in ['epi','papers']:c.install(n,c.BASE/'examples'/(n+'.jsonl'))
    def test_isolation(self):
        rows=list(c.load(['epi','papers','epi']))
        self.assertEqual(list(map(key,rows)),['epi:1','epi:2','papers:1'])
        self.assertFalse(card(rows[2],[{'source':'epi:1'}])['个人笔记'])
    def test_leak(self):
        with self.assertRaises(ValueError):c.normalize('x',dict(id=1,text='x',answer='B'))
        with self.assertRaises(ValueError):c.install('answers',c.BASE/'examples/epi.jsonl')
        with self.assertRaises(FileExistsError):c.install('epi',c.BASE/'examples/epi.jsonl')
    def test_grade(self):
        self.assertEqual(c.grade('epi',{'1':'B'},{'1':'B','2':'C'})['accuracy'],.5)
