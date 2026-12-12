# Maryland Watch (PG County Watch)

Public site: https://watch.agentkodak.com/pg-county/ (GitHub Pages, served from `docs/`).

Independent. Not a government site.

## How it works

- `content/` is what the site shows. It comes from the export in `~/Documents/GitHub/maryland-watch-content/content/`. Don't edit it by hand. Ask the research chat for a new export, then copy it over this folder.
- `tools/check.py` is the safety check. It fails if anything private, unapproved or unlabeled is present.
- `tools/build.py` writes the site into `docs/`.
- `assets/` holds the CSS, JS and self-hosted fonts (Inter and Anton, SIL Open Font License).
- `tools/vendor/` holds two pure-Python libraries the build uses: `markdown` (BSD) and `segno` for QR codes (BSD).

## Update the site

```
rm -rf content && cp -R ~/Documents/GitHub/maryland-watch-content/content ./content
python3 tools/check.py && python3 tools/build.py
```

Then commit and push in GitHub Desktop. GitHub Pages publishes in a minute or two.

## Private preview (never commit)

```
python3 tools/build.py --preview ~/Documents/GitHub/maryland-watch-content/drafts
cd ../maryland-watch-preview && python3 -m http.server 8000
```

Open http://localhost:8000/pg-county/. The preview is written to `../maryland-watch-preview/`, outside this repo, so it can't be committed by accident. It holds missions Lawrence has not approved.

## One-time GitHub Pages setup

1. In GitHub Desktop: File > Add Local Repository > choose this folder > Publish repository (Public, under lawrencetotimeh).
2. On github.com: Settings > Pages > Source: Deploy from a branch > `main` / `/docs`.
3. Custom domain: `watch.agentkodak.com` (the `docs/CNAME` file sets it). Turn on Enforce HTTPS once the check passes.
4. Cloudflare (agentkodak.com): add a CNAME record, name `watch`, target `lawrencetotimeh.github.io`, proxy OFF (grey cloud).
