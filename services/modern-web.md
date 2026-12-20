# Modern Web Guidance

Guides by the Chrome team ([source](https://github.com/GoogleChrome/modern-web-guidance), Apache-2.0), one per UI task or platform feature: code, common mistakes, browser support, fallback. They are read as files from `~/.workflow/modern-web-guidance/`. The mockup, the project's rules and its UI kit win over a guide.

## Find and read

1. List the candidates by two or three English words for what the user sees or for the platform feature:

   ```sh
   jq -r '.[] | "guides/\(.category)/\(.id).md (\(.tokenCount) tokens) \(.description)"' ~/.workflow/modern-web-guidance/guides.json | grep -iE 'carousel|slider'
   ```

   Nothing fits: one more try with synonyms, then build without a guide.
2. Read the one or two that fit the task, whole; from one over 5000 tokens, the sections that apply. A guide that sends you to `retrieve "<id>"` means the file of that id, its path as in the list.

## Browsers

A guide calls a feature safe once it is "Widely available", which is newer than many projects' floor. Compare each feature's "Supported by" line with the card's "Browsers" (no card: `browserslist` or the build target). A feature newer than the floor:

- decoration (parallax, drift, an entrance or hover effect) goes under `@supports`; an older browser shows the block static, complete and readable;
- a scene or a behaviour the mockup or the task asks for also gets a fallback that does the same in the older browser, the guide's or the project's JS.

## Record

Each guide read gets a line in the task file's Decisions: `Guide: <id> — <what it changed in the code, or "nothing">`.

## Install and update

The folder is missing, or a newer version is wanted (put its number here too):

```sh
d=$(mktemp -d) && cd "$d" && npm pack modern-web-guidance@1.0.5 --silent && tar xzf ./*.tgz
to=~/.workflow/modern-web-guidance && mkdir -p "$to" && rm -rf "$to/guides"
cp -R package/skills/modern-web-guidance/guides package/skills/modern-web-guidance/gen/guides.json package/LICENSE package/package.json "$to/"
```

The package's own skill and CLI stay uninstalled: the skill fires on every markup edit, and the CLI downloads the latest version on each call and reports searches to Google.
