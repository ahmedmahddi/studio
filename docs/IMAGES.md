# ChatGPT illustration workflow (M3)

Original ChatGPT illustrations are the default for psychology, philosophy, abstract science and
thought experiments. Authenticated archival material stays where documentary accuracy needs it,
such as real people, places and events (example: the 1880 William James portrait).

## Owner steps (no renaming, resizing or sorting)

1. Open `projects/<id>/IMAGE_PRODUCTION_BRIEF.md` and paste all of it into one new ChatGPT
   conversation.
2. Download each image as it appears. If ChatGPT pauses, reply **next**.
3. Put the downloads in one ZIP and give it to Claude.

## What the studio does

| Command | Result |
|---|---|
| `image-brief <id>` | Builds the brief from `image_manifest.json`. Every prompt is self-contained: style, palette, recurring character, composition, camera, light, depth layers, rules. Intended times follow the narration. |
| `import-images <id> <zip>` | Unpacks the ZIP safely: path traversal, size limits and images only. It matches each file by the shot code in its name, otherwise by ChatGPT's download timestamp in brief order, checking shape and transparency per slot. It then optimises the file (plates become JPEG q93 4:4:4, layers become lossless PNG) and records provenance: prompt, prompt hash, ZIP and member hashes. Each image is registered in `assets.json` as an owned, commercially usable asset. A labelled contact sheet (`assets/image_import_sheet.jpg`) is written for review. |

## Rights

OpenAI's Terms of Use assign ownership of outputs to the user. The prompts forbid:
- real or recognisable people;
- brands and trademarks;
- copyrighted characters;
- named-artist styles;
- any text.

Purely AI-generated images may have limited copyright protection of their own. That does not
restrict our use, but others could reuse them.

The `assets` approval gate still applies: the owner reviews the contact sheet before approving.
