# Text Insight Studio

Turn meeting notes, articles, and project updates into a short summary, keywords, action items, and reading stats — locally, in seconds, with no uploads and no dependencies.

**Live demo:** https://huggingface.co/spaces/katherine60/text-insight-studio

## Why this exists

Long notes hide the decisions and next steps. Text Insight Studio gives you a first-pass brief you can verify at a glance: every summary sentence is copied from your original text, and every action item is matched by a transparent pattern.

## What it does

- **Extractive summary** — picks the most representative sentences from the original text.
- **Keywords** — surfaces the most frequent meaningful terms.
- **Action items** — detects patterns such as `TODO: ...`, `Maria will ...`, `We need to ...`, and `Please ...`.
- **Reading stats** — word count, sentence count, average sentence length, and estimated reading time.
- **Markdown report** — download or save a clean report you can paste into your notes.

## Try it in one minute

Open the [live demo](https://huggingface.co/spaces/katherine60/text-insight-studio), keep the pre-filled sample or paste your own text, and click **Analyze text**. Your text never leaves your browser.

## Command-line version

Requires Python 3.10+. There are no third-party dependencies.

```bash
python3 text_insight.py examples/sample.txt --sentences 2
python3 text_insight.py examples/sample.txt --sentences 2 --output report.md
cat examples/sample.txt | python3 text_insight.py
```

Example output for `examples/sample.txt` is in [`examples/sample-report.md`](examples/sample-report.md).

## Run the tests

```bash
python3 -m unittest discover -s tests -v
```

## How it works

1. Sentences are scored by how often their meaningful words appear across the whole text, normalized by sentence length, with a small bonus for early sentences.
2. Keywords are the most frequent meaningful words after removing common stopwords.
3. Action items are matched with explicit regular-expression patterns — no guessing, no generated text.

## Honest limitations

- This is a **rule-based, extractive** tool. It is not a language model and it never rewrites your text.
- It works best on English text with clear sentence punctuation.
- Action-item detection only finds items written in the supported patterns; it will miss implied tasks.
- Keyword extraction is frequency-based, so very short texts produce weaker keywords.

## Privacy

The demo runs entirely in your browser and the CLI runs entirely on your machine. Nothing is uploaded anywhere.

## License

MIT — see [`LICENSE`](LICENSE).
