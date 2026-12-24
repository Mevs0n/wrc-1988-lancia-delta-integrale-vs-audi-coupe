# Putting the game on the web

The game is a folder of files: `npm run build` makes `dist/` (about 220 MB in 150 files, none larger than 17 MB). Any web server with HTTPS can deliver it, also from a sub-folder.
There is no server part: name, settings and season stay in the browser of the player.

## What a rush costs (December 2026)

50,000 visitors x 220 MB = 11 TB and about 8 million requests in a few days. That is the upper limit: phones and tablets get a page of 130 kB instead of the game, and a second visit loads next to nothing, because the browser keeps the files.

| Host | What matters | Price of such a rush |
| --- | --- | --- |
| **Cloudflare Pages** | requests for files are "free and unlimited" on every plan; 25 MiB per file, 20,000 files; about 330 cities | **0 $** |
| AWS CloudFront, flat rate "Pro" | 50 TB and 10 million requests a month | 15 $ a month |
| bunny.net, volume network | .005 $ per GB, 10 places in the world | about 60 $ |
| Vercel Pro with flat rate network | 50 TB, 10 million requests; delivering large files is not what it is meant for | 40 $ a month |
| Netlify | 20 credits per GB | about 1,500 $ |
| GitHub Pages | 1 GB per site, 100 GB a month | impossible, enough for 450 visitors |
| Hugging Face, static Space | free, 3,000 files per address in 5 minutes | good as a second address |
| itch.io | 1,000 files, 500 MB together, 200 MB per file | good as a second address |

Recommended: Cloudflare Pages with an own domain (about 10 $ a year), and the same build on itch.io or Hugging Face as a second address.

## First time

```sh
npm ci && npm run build                                    # ends with an error when something private is in dist/
npx wrangler login                                         # opens the browser
npx wrangler pages project create rally1988 --production-branch main
npx wrangler pages deploy dist --project-name rally1988 --branch main
```

Then in the dashboard, project `rally1988`, *Custom domains*: add the domain. The folder can also be dropped into the dashboard by hand (at most 1,000 files).

## A server of your own

Any program that delivers files will do.

* In front of it belongs something with HTTPS, WebGPU does not work without: a proxy like Caddy or nginx.
* The cache in front must keep `/assets/*` and `/code/*`, else every visitor pulls 220 MB from your server. Cloudflare knows the `.pack` files only after *Caching > Cache Rules*: these two folders "Eligible for cache".
* Cloudflare may limit a site on the small plans that sends mostly large files through its cache instead of a product made for them, such as Pages ([terms](https://www.cloudflare.com/service-specific-terms-application-services/)). For a rush Pages is the safe way.

## Every release

1. `index.html`: put the address of the site in front of the picture (`og:image`), otherwise links on social networks have no picture. A new `public/preview.jpg` if the game looks different now.
2. Delete what is only for development: `public/assets/car_dummy`, folders named `*_lab`, `*_wip`, `*_new`.
3. `node tools/check_release.mjs` (the repository) and `npm run build` (checks `dist/`). Both must say "Nothing private found". Names that only you know go into `.release-private`, one per line.
4. `npx wrangler pages deploy dist --project-name rally1988 --branch test` gives a preview address. Open it in Chrome, Safari and Firefox, twice each: the second visit must start without loading.
5. The same with `--branch main`, better not in the busiest hour: whoever is loading data in that minute and gets a file of the new version has to load the page again. Players are not disturbed, and only files that changed are loaded anew. An older version comes back with *Deployments > Rollback*.
6. Second address: itch.io takes `dist/` as a zip ("This file will be played in the browser"), a static Space takes the files themselves.

## Afterwards

* `curl -sI https://ADDRESS/assets/manifest.json` must answer 200 and `cache-control: public, max-age=0, must-revalidate`, `/code/…` must say `immutable`, a wrong address 404.

## Sources

Cloudflare: [Pages limits](https://developers.cloudflare.com/pages/platform/limits/).
Others: [CloudFront](https://aws.amazon.com/cloudfront/pricing/), [bunny.net](https://bunny.net/pricing/cdn/), [Vercel](https://vercel.com/pricing), [Netlify](https://www.netlify.com/pricing/), [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits), [Hugging Face](https://huggingface.co/docs/hub/rate-limits), [itch.io](https://itch.io/docs/creators/html5).
