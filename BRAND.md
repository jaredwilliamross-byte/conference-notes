# Between Conferences: brand

Minimalist ink. Paper, ink, and one quote mark. The words carry the design.

## Colors
| Name  | Hex       | Use |
|-------|-----------|-----|
| Paper | `#F5F3EE` | Backgrounds everywhere |
| Ink   | `#1A1A1A` | Type, quote mark, scenes, buttons |
| Ink 2 | `#3A3834` | Body text |
| Muted | `#8A857C` | Labels, speaker names, wordmark |
| Rule  | `#DAD6CE` | Hairlines, horizon lines |
| Haze  | `#E4E0D7` | Ground and mountain fills in scenes |

## Type
- **Lora** (serif): quotes, headlines, talk titles. Italic for emphasis.
- **Manrope** (sans): labels, small print, buttons. Spaced capitals for the wordmark.

## Marks
- **Wordmark:** BETWEEN CONFERENCES in Manrope 500, letter-spaced capitals.
- **Symbol:** an opening quote mark (“) in Lora. The favicon is a paper quote mark on an ink square.

## Ink scenes
Each quote gets a small ink scene that fits its meaning. Scenes suggest the gospel without depicting the Savior.

| Scene | Use for |
|-------|---------|
| boat | trials, storms, deliverance, being carried |
| olive | growth, identity, being rooted, covenant Israel |
| mountain | temples, covenants, the path upward, walking by faith |
| lighthouse | light, testimony, example, rescue |
| sprout | faith, testimony as a seed, beginnings |
| gate | coming unto Christ, repentance, invitation |
| bridge | unity, reconciliation, connection |
| birds | sharing, inviting, gathering, going forth |

## Rules
- Lots of empty space. One quote, one scene, one signature.
- No Church logo, temple photos or Christus imagery. No AI images of the Savior.
- Independent study resource, not an official Church publication.

## Making quote graphics
`scripts/social/render.html` draws the scenes and lays out quotes in three sizes:
square (1080×1080), story (1080×1920) and pin (1000×1500).
Serve `scripts/social/` with `python3 scripts/social/server.py` (port 8742), open
`http://127.0.0.1:8742/render.html`, and call `quoteCard(format, {text, speaker, title, scene})`.
`save()` writes PNGs to `scripts/social/out/` (ignored by git).
