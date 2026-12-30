import unittest,tempfile,json
from unittest.mock import patch
from pathlib import Path
import exam as e
class Exam(unittest.TestCase):
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(e.c,'ROOT',Path(tmp)):
            e.c.install('sample',e.c.BASE/'examples/epi.jsonl')
            jobs=e.prepare('sample','qwen')
            key=Path(tmp)/'key.json'
            log=[]
            def fake(body,metrics):
                self.assertFalse(key.exists())
                self.assertEqual(set(json.loads(body['messages'][1]['content'])),{'text','question','options'})
                if len(log)==1:key.write_text('{"1":"B","2":"C"}')
                return dict(choice='B',reason='模拟')
            self.assertEqual(e.solve(jobs,fake,key,'sample',log.append)['wrong'],['2'])
            with self.assertRaises(ValueError):
                e.solve(jobs,lambda *_:dict(choice='Z',reason='模拟'),key,'sample',log.append)
    def test_budget(self):
        clock=[0]
        send=e.limited_sender(lambda b,m:clock[0])
        b={'model':e.MODELS['qwen'],'max_completion_tokens':480}
        with patch.object(e.time,'monotonic',lambda:clock[0]),patch.object(e.time,'sleep',lambda n:clock.__setitem__(0,clock[0]+n)),patch('builtins.print'):
            self.assertEqual([send(b,{}) for _ in range(3)],[0,0,61])
