# Content Department: Evidence-First Draft Packaging

## What is implemented

`scripts/content_package_builder.py` packages a prepared Chinese-language draft into a platform-oriented Markdown artifact for Toutiao and Douyin. It carries through the supplied source links and requires every structured factual claim to reference known source IDs. It rejects missing sources, duplicate IDs, non-HTTPS source URLs, unknown references, and very short article bodies.

## What this does not do

- It does not search the web or verify that a source is true, current, or authoritative.
- It does not write original research or generate facts.
- It does not generate images, voice, or video files.
- It does not connect to Toutiao/Douyin accounts, upload, schedule, or publish.
- It does not bypass platform review or AI-content labeling requirements.

## Input

Provide a UTF-8 JSON file with:
- `title`, `summary`, and `article` strings;
- `sources`: objects with unique `id`, `title`, and HTTPS `url`;
- `claims`: objects with factual `text` and one or more `source_ids`.

## Run

```bash
python scripts/content_package_builder.py --input content-input.json --output content-output
```

The result is `content-output/platform-content-package.md`. Every result remains a draft pending human source verification and editorial review. External publication requires explicit user approval.
