# redtailworks.photos

The photography website of Redtail Works, McMinnville, Oregon. Served by GitHub Pages at **https://redtailworks.photos**.

All photographs, the logo and the code are © Redtail Works, all rights reserved. **No AI training or use of any kind.** See [LICENSE](LICENSE) and the site's [legal page](https://redtailworks.photos/legal.html).

## How it's built

Plain HTML, CSS and JavaScript, with no build step.

| Path | What it is |
|---|---|
| `index.html` | Home: carousel, about, galleries, services, contact |
| `set.html?s=<slug>` | One gallery, with the photo viewer |
| `legal.html` | Usage rights and terms |
| `data/sets.js` | Gallery list (generated) |
| `assets/img/full`, `assets/img/thumb` | Web-sized photos, metadata stripped |
| `assets/brand/` | Logo master and traced SVGs |
| `tools/import_photos.py` | Turns photo folders into the galleries |

## Adding or changing a gallery

1. Put the finished photos in a folder under `OneDrive\Desktop\FinishedPhotos`.
2. Add a line for it to `SETS` in `tools/import_photos.py` (slug, folder, title, place, description, cover).
3. Run `python tools/import_photos.py`, then commit and push.

Pushing to `main` publishes the site.
