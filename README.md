# Ludo Finds

Strange, clever and giftable things from Amazon, in English, for shoppers in the US. The earlier Balkan site is saved in the branch `balkan`.

## It runs by itself

Every day at 05:23 UTC the site is tested and rebuilt with a new find of the day, finds dated today go online, and a phone notification goes out.
If a test fails, the old site stays online and the phone gets a message. New finds are added to `data/finds.json`; a later date in `added` puts one in the queue.

## Settings (`config.json`)

- `amazon_tag`: the Amazon Associates store ID, for example `something-20`. It is public, not a secret. It turns on ad links and the sentence Amazon requires
- `hide`: finds to take off the site, for example `["toilet-golf"]`
- `contact`: a public email for the About page, `analytics_token`: Cloudflare Web Analytics

## Secrets (Settings → Secrets and variables → Actions)

`CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `NTFY_TOPIC`. Never put them in a file: this repository is public.

## Amazon rules this site follows

No exact prices, star ratings, reviews or Amazon photos, because those need Amazon's product data access (10 sales in 30 days). Price levels are rough.
Pictures in `site/img` are our own 3D illustrations, so they can also be used in videos. Links are never shortened or hidden.

## Files

`build.py` and `site/` the website, `finder/tell.py` notifications, `dist/feed.json` finds and hooks for Clip Studio, `tools/pictures` the scripts that draw the pictures (Blender, not used by the site).
On a computer: `python -m unittest discover -s tests` and `python build.py --preview folder`. Python 3.12+, nothing to install.
Font: Archivo (SIL Open Font License, text in `site/fonts`).
