import unittest,json
from unittest.mock import patch
import groq_demo as g
class Demo(unittest.TestCase):
    def test_request(self):
        q='我不想婚前住一起但又舍不得和男友分手'
        docs=g.retrieve(q)
        self.assertEqual(set(docs),{'D1','D2'})
        body=g.payload(q,docs)
        self.assertEqual(json.loads(body['messages'][1]['content']),{'问题':q,'自建资料':docs})
        with patch.object(g.http.client,'HTTPSConnection') as conn:
            r=conn.return_value.getresponse.return_value
            r.status=200
            output=dict(answer='示例',limits='示例',principle='示例',sources=['D1'])
            r.read.return_value=json.dumps({'choices':[{'message':{'content':json.dumps(output)}}]})
            result=g.generate(body,'test')
            g.validate(result,docs)
            result['sources']=['D5']
            with self.assertRaises(ValueError):g.validate(result,docs)
            r.status=429
            with self.assertRaisesRegex(SystemExit,'429'):g.generate(body,'test')
            self.assertEqual(conn.return_value.request.call_count,2)
    def test_offline(self):
        with patch.object(g,'generate') as send,patch('builtins.print'):
            g.run('加班',True)
            with self.assertRaises(SystemExit):g.run('天气预报')
            send.assert_not_called()
