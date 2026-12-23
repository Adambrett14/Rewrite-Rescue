# Rewrite Rescue

[Open Rewrite Rescue](https://rewrite-rescue.vercel.app/) · Try the example with Scan only to see the diagnostics without spending credits.

Paste English prose or drop in a text or Markdown file. **Rewrite** gives you an edited draft with a word-by-word comparison. **Scan only** runs the original Python diagnostics without spending model credits.

## How it works

1. The original scanner checks lexical clusters, repeated syntax, sentence rhythm and pasted artifacts. Its findings keep their severity, example, explanation and suggested action.
2. A rewrite passes those findings, the draft and your editing settings into the original revision service. The model receives the full [eleven-stage editing guide](src/prompts/transformation_manifest.md) in a single request, including instructions to review its work. Dense reports are grouped for the model. The complete findings remain available in the interface.
3. The server checks protected quotations, scans the revision again, and compares quotes, links, citations, numbers and dates, placeholders and negation. Review warnings in context. Counts cannot verify meaning, attribution or factual accuracy.
4. Compare both versions, inspect changes, see questions for missing details, then copy or download the revision. The word comparison runs in the browser.

Editing style defaults to a balanced pass that follows the draft. Optional controls include revision strength, a writing sample, genre, tone, structure, missing details, cleanup and review level. You can still use the original Streamlit interface locally.

## Data and limits

The web app has no account or saved draft history. Scans send the draft to the server. Rewrites send the draft and optional style sample through the server and MetaForge to Gemma 4 31B on Ollama Cloud. One attempt uses at most one model call from the portfolio’s shared allowance of 100 per UTC day. With a personal OpenAI key, rewrites go through the server directly to GPT-5.4 mini and use that key’s billing. There is no automatic provider switch. Reload or choose Gemma to clear the key. Provider policies apply. Remove confidential details first.

Rewrites accept up to 10,000 characters and samples up to 2,000. The model can run out of room for long replies. Try sections of about 4,500 characters in that case. Scans accept up to 30,000 characters.

The scanner describes patterns in writing. It cannot determine authorship.

## Development

Use Python 3.12 in a virtual environment. For the web edition alone install `pydantic==2.13.4` and run `python local.py`. Open http://127.0.0.1:4393 in your browser. Scan only works without a model. Live rewrites use the configured provider.

For the original app and tests run the following commands. Use Node 22 for the comparison tests.

```sh
python -m pip install -r requirements.txt
python -m pytest
node --test tests/diff.test.mjs
streamlit run app.py
```

The Streamlit demo supports offline deletion-only edits. Keep secrets, personal samples and drafts out of the repository.

## Hosting

Vercel serves the public directory and the Python function in `api/rescue.py` from the project root. The hosted app uses the dependencies in `pyproject.toml`. The development server, local Streamlit dependencies and tests are excluded by `.vercelignore`. For a fork, use your own gateway and quota in `src/providers/hosted.py` before enabling live rewrites.

## License

[MIT](LICENSE). The bundled Geist font is distributed under its [Open Font License](public/OFL.txt).
