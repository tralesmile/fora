# To Vredi

A site in English and Serbian with useful things, chosen by buyer ratings and sales. It shows the full price
with VAT and customs for Serbia, North Macedonia, Bosnia and Herzegovina and Montenegro, and earns from AliExpress affiliate links.
The name and address are `name` and `url` in `config.json`.

## It runs by itself

Every day around 05:23-06:23 Skopje time: new prices, sold-out products removed, up to 3 new products online (12 on the first day), then a
phone notification. Nobody approves anything. A product needs 94% positive ratings and 500 orders, passes a list of blocked types and
brands, and an AI check. Tests run before every publish. If one fails, the old site stays online and the phone gets a message.

To sell something new, add a category with its English and Serbian name to `categories` and its search words to `searches` in `config.json`.

To take a product off the site, put the last part of its address into `hide` in `config.json`, for example `"hide": ["glass-oil-sprayer"]`.

## Secrets (Settings → Secrets and variables → Actions)

| Name | From |
|---|---|
| `ALI_APP_KEY`, `ALI_APP_SECRET`, `ALI_TRACKING_ID` | AliExpress Portals / Open Platform |
| `GEMINI_API_KEYS` | the same Gemini key Clip Studio uses |
| `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` | Cloudflare, the same as Clip Studio |
| `NTFY_TOPIC` | the topic name in the ntfy app |

Never put them in a file: this repository is public.

## Files

- `config.json` settings, searches, limits
- `data/picks.json` 12 researched products shown until the shop is connected. Their pictures (`site/img`) are our own 3D illustrations
- `data/products.json` real products from the shop, `data/last_run.json` what the last run did
- `data/tax.json` VAT and customs rules with sources. **Check them every few months**, then update the date in `build.py`
- `finder/` lookup, choosing, texts, notifications. `build.py` and `site/` the website
- `dist/feed.json` products with a video hook in both languages, for Clip Studio

On a computer: `python -m unittest discover -s tests` and `python build.py --preview folder`. Python 3.12+, nothing to install.
Font: Schibsted Grotesk (SIL Open Font License, text in `site/fonts`).
