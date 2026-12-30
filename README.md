# Nirvana · 涅槃

A local-first reading and reflection prototype for Chinese texts.

When a situation reminds you of something you read, can you recover the passage, check what it actually says, and revisit your own interpretation? Nirvana keeps the source, personal notes and model inferences in separate fields.

## Try it offline

Use Python 3.11+ from the repository root. The included examples are synthetic. No API key or model download is needed for these commands.

```sh
python3 corpora.py add papers examples/papers.jsonl
python3 nirvana.py 自动化 --corpus papers
python3 nirvana.py 加班 --rag --preview
python3 -m unittest
```

The first search returns `papers:1`, a simulated study about transition costs. The preview separately shows the question and evidence selected from a small built-in demo collection. It sends no request.

## How it works

- **Retrieval** — `corpora.py` imports named collections. `nirvana.py` searches locally and identifies each result by collection and ID. The default mirror mode needs separately supplied data.
- **Optional semantic search** — install dependencies with `python3 -m pip install -r requirements-semantic.txt`. Place the tokenizer.json and model_quantized.onnx files from Xenova/bge-small-zh-v1.5 in `data/bge/`. Add `--semantic` to the search command.
- **Optional generation** — removing `--preview` from the demo allows a confirmed request to Groq. The separate `--rag --public` mode uses mirror excerpts. Review the outgoing text and use only material you may share. A matching quotation alone cannot establish that a model interpreted it correctly.
- **Evaluation** — the exam fixtures exercise grading against an answer key. They do not measure whether a reader has internalized an idea.

## Privacy and scope

Keep corpora and personal exports under `data/` or `private/`. Both are ignored by Git. Local files are not encrypted by this application. The repository excludes reading histories, model weights, private experiments and third-party texts.

Next steps include linking confirmed reading events to reflections and tracking how a reader revises a view after trying it in practice. A topic label alone never establishes that someone read a passage.
