from copy import deepcopy

def obj(**fields):
    return dict(type='object', properties=fields, required=list(fields),additionalProperties=False)

def strict_request(base,docs):
    body=deepcopy(base)
    string={'type':'string'}
    evidence=obj(id=dict(type='string',enum=list(docs)),quote=string,view=string)
    schema=obj(insufficient=dict(type='boolean'),evidence=dict(type='array',items=evidence),
               principle=string,application=string,limits=string,question=string)
    body['response_format']=dict(type='json_schema',json_schema=dict(name='reading_analysis',strict=True,schema=schema))
    body['messages'][0]['content']=body['messages'][0]['content'].replace('资料不足时仅返回 {"insufficient":true}。','资料不足时 insufficient 为 true，证据数组留空，其他字符串留空。资料充分则 insufficient 为 false。')
    body['max_completion_tokens']=4096
    return body
