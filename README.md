# Apps

Small installable web apps, one per folder, served by GitHub Pages at https://tribbles69.github.io/apps/

| App | Folder |
| --- | --- |
| Dragon Throat: physical-model dragon/dinosaur voice synth | `dragon-throat/` |
| Rivals: five simulated training rivals on the same plan, ranked against your logged lifts (synced daily from Ironlog via `rivals/tools/sync.py` → `rivals/data.json`) | `rivals/` |

Each folder is self-contained (its own `index.html`, `manifest.webmanifest`, `sw.js` and icons), so each app installs separately.
