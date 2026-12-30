import json, unittest
from unittest.mock import patch
import public_rag as g
class Public(unittest.TestCase):
    def test_boundary(self):
        q='我不想婚前住一起'
        d={'text':'双方需要事先充分协商。','my':'私人记录','notes':'私人记录'}
        docs,body=g.build(q,d)
        self.assertEqual(json.loads(body['messages'][1]['content']),{'问题':q,'文章片段':{'P1':d['text']}})
        r=dict(evidence=[dict(id='P1',quote=d['text'],view='协商')],principle='协商',application='沟通',limits='存在差异',question='你愿意吗？')
        self.assertIn('模型建议',g.render(r,docs,q))
        r['application']='不妨短暂同住几天'
        with self.assertRaises(SystemExit):g.render(r,docs,q)
        r['evidence'][0]['quote']='这里是虚构的原文引用'
        with self.assertRaises(ValueError):g.render(r,docs,q)
    def test_offline(self):
        d=dict(text='双方需要事先充分协商。',title='测试',created='',url='')
        with patch.object(g,'select',return_value=d),patch.object(g,'generate') as mock,patch('builtins.print'):
            g.run('问题',True)
            mock.assert_not_called()
    def test_line_breaks(self):
        src='第一句有四字。\n\n第二句不同。'
        self.assertEqual(g.source_quote(src,src.replace('\n','')),src)
        for q in ['第一句有四字。第二句相同。','第一句有四字。第二句同。','第一句有四字，第二句不同。']:
            with self.assertRaises(ValueError):g.source_quote(src,q)
    def test_negative_trial(self):
        docs={'P1':'个人的意愿不能自动变成他人义务。'}
        r=dict(evidence=[dict(id='P1',quote=docs['P1'],view='概括')],principle='原则',application='定期见面，而不是短暂同居或试住。',limits='限制',question='？')
        g.render(r,docs,'不想婚前住一起')
        r['application']+='但也可以试住。'
        with self.assertRaises(SystemExit):g.render(r,docs,'不想婚前住一起')
