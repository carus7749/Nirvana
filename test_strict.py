import unittest
from strict_output import strict_request
from public_rag import build,render

class Strict(unittest.TestCase):
    def test_schema(self):
        d,b=build('问题',{'text':'这是一段模拟的文章内容。'})
        s=strict_request(b,d)
        self.assertEqual(b['response_format']['type'],'json_object')
        self.assertNotIn('资料不足时仅返回',s['messages'][0]['content'])
        self.assertEqual(b['messages'][1],s['messages'][1])
        schema=s['response_format']['json_schema']['schema']
        item=schema['properties']['evidence']['items']
        for part in [schema,item]:
            self.assertEqual(set(part['required']),set(part['properties']))
            self.assertFalse(part['additionalProperties'])
        self.assertEqual(item['properties']['id']['enum'],['P1'])
        self.assertIn('不足',render({'insufficient':True},d,'问题'))
