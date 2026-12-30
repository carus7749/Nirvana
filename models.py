"""Shared structured requests for Groq tasks."""
import json
from groq_demo import generate
MODELS={'gpt':'openai/gpt-oss-120b','qwen':'qwen/qwen3.8-27b'}
def structured(model,prompt,data,schema,name,limit=2048):
    if model not in MODELS.values():raise ValueError('未注册的模型')
    return dict(model=model,temperature=0,max_completion_tokens=limit,reasoning_effort='low',
        response_format=dict(type='json_schema',json_schema=dict(name=name,strict=True,schema=schema)),
        messages=[dict(role='system',content=prompt),dict(role='user',content=json.dumps(data,ensure_ascii=False))])
