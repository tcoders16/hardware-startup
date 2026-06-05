# Kavach — Brand Guidelines v1.0

> **Tagline:** Protection layer over your hardware.

---

## The brand at a glance

**Kavach** (Sanskrit: कवच, "armor/shield") is a hardware + SaaS startup serving Indian SMB manufacturers. We install edge gateways on factory machines (Haitian MA2 injection molding presses and similar), stream sensor data to the cloud, and use ML to predict failures before they happen — saving shop owners the ₹2-5L/day they lose to surprise downtime.

The name has two locks:
- **For the customer:** Kavach is the *protective hymn* recited for Lord Ganesh — instantly recognizable in any Indian factory.
- **For the product:** Kavach is the digital armor between the machine and the breakdown — direct, no translation needed.

**The brand promise:** *We see the breakdown before it sees you.*

---

## The mark

The Kavach mark is a calligraphic, single-contour silhouette of Lord Ganesh — a meditating profile reduced to its essential strokes. It carries five elements:

1. **Head outline** — a continuous teal contour that wraps the head, the ear, and back of the skull in one flowing stroke. The single-contour construction is what gives the mark its calligraphic, ink-on-paper quality.
2. **Left face line** — a short curve descending from the brow into where the trunk begins. Defines the front of the face.
3. **Trunk spiral** — the hero element. A graceful curl flowing down and inward, terminating in a tight spiral on the right.
4. **Three progressive tilak stripes** — short, medium, long. Left endpoints touch the head curve; right endpoints fan outward. Painted on the upper brow, like traditional saffron tilak.
5. **Ember laddu dot** — a single orange dot sitting at the terminus of the trunk's curl. Represents the laddu Bappa holds, AND functions as the alert signal in our product's UI.

The orange appears exactly **twice** in the mark: top (tilak) and bottom (laddu). Frames the composition diagonally.

**Stroke weight:** 2.2 units in the master 100×110 viewBox (head and trunk). Tilak lines: 1.8 units. Maintain this ratio at all sizes.

**No additions allowed.** No eyes. No tusks. No om symbol. No kalash. The mark is intentionally stripped — this is the floor of minimalism. Adding anything breaks the design.

---

## Color system

Three colors. Strict hierarchy. Restraint is the aesthetic.

| Role | Name | Hex | RGB | Usage |
|---|---|---|---|---|
| **Primary ink** | Forest Teal | `#1F4D45` | `31, 77, 69` | 80% of all surfaces — wordmark, mark strokes, body text, headers |
| **Surface** | Warm Cream | `#FFF8EE` | `255, 248, 238` | All backgrounds — cards, pages, dashboards |
| **Accent** | Ember Orange | `#C2410C` | `194, 65, 12` | The laddu dot, the tilak stripes, ALERT states only |

**Dark mode surface:** `#1F2A28` (deep teal-black). On dark surfaces, the mark strokes flip to Warm Cream; ember stays ember.

**Color rules:**
- Ember Orange is the rarest color. Use it for the laddu, the tilak, and alert/error states only — never for body text, buttons, or decoration.
- Forest Teal carries all readable text. Never use ember for paragraphs.
- Warm Cream is *always* the background — never use pure white. The cream gives the brand its Indian warmth.

---

## Typography

| Role | Font | Weight | Notes |
|---|---|---|---|
| **Wordmark** | JetBrains Mono (fallback: SF Mono, Söhne Mono, ui-monospace) | 500 (Medium) | Lowercase only. Letter-spacing: -4%. Never bold. Never uppercase. |
| **Headings** | Geist Sans (fallback: Inter) | 500–600 | Sentence case. Never ALL CAPS. |
| **Body** | Inter | 400 | 16px / 1.7 line-height for paragraphs. |
| **Numbers, sensor data, metrics** | JetBrains Mono | 400–500 | Monospace anywhere numbers matter (dashboards, gateway labels, serial numbers). |

The mono wordmark is the SF-tech tell. It signals "we build infrastructure." Never set the wordmark in a humanist sans like Inter — that would make Kavach look like a consumer app instead of an industrial SaaS.

**Wordmark capitalization:** Always lowercase. `kavach`. Never `KAVACH` or `Kavach` in branded contexts.

---

## Lockups

The mark and wordmark are usually presented together as a lockup. Three approved lockups:

1. **Horizontal (primary)** — mark on the left, wordmark on the right. Mark height = wordmark cap-height. Use for website headers, business cards, email signatures, presentation footers.

2. **Stacked (square contexts)** — mark above, wordmark centered below. Use for app icons, social avatars, square stickers.

3. **Mark only (favicon contexts)** — no wordmark. Use for browser tabs, dock icons, OS app tiles, the laser-etched gateway box label, anywhere space is tight.

**Clear space:** Always leave at least the height of one "k" character around any lockup. Never crowd the mark.

**Minimum sizes:**
- Mark only: 16px wide minimum
- Horizontal lockup: 100px wide minimum  
- Stacked lockup: 80px wide minimum

---

## What NOT to do

- ❌ Do not recolor the mark in any color outside the three-color palette
- ❌ Do not add gradients, shadows, glows, or 3D effects to the mark
- ❌ Do not stretch, skew, or rotate the mark
- ❌ Do not add eyes, tusks, an om symbol, a kalash, or any additional Bappa elements
- ❌ Do not use the wordmark in uppercase or title case
- ❌ Do not pair the wordmark with a non-monospace font
- ❌ Do not use pure white (`#FFFFFF`) for backgrounds — always warm cream
- ❌ Do not use ember orange for body text, buttons, or decorative purposes
- ❌ Do not place the mark on a busy photographic background without a cream backing card

---

## Voice and tone

| | Voice trait | Example |
|---|---|---|
| ✅ | Direct, honest, technical | *"We catch the failure 48 hours before it hits."* |
| ✅ | Warm but professional | *"Your machines deserve a kavach."* |
| ✅ | Hindi/English code-mixing where natural | *"Neend aati hai, machine safe hai."* (You sleep, the machine is safe.) |
| ❌ | Marketing fluff | ~~"Revolutionary AI transforms manufacturing"~~ |
| ❌ | Over-spiritual | ~~"Divine protection through ancient wisdom"~~ |
| ❌ | Tech-bro jargon | ~~"Disrupting industrial IoT with ML-first architecture"~~ |

---

## Brand story (for pitches, About page, investor decks)

> **Kavach is the digital armor for India's industrial backbone.**
>
> Every day, 50,000+ small plastic manufacturers in Gujarat, Maharashtra, and Tamil Nadu lose ₹2-5 lakhs to a single machine breakdown. The shop owner can't sleep. The order is at risk. The repair costs more because the bearing has already cascaded into a gearbox failure.
>
> We install a small edge gateway on the Haitian MA2 injection molding machine. It streams pressure, temperature, vibration, and cycle data to the cloud. Our models — trained on tens of thousands of failure events — predict the failure 48–72 hours before it happens. The shop owner gets a WhatsApp alert: *"Bearing on Press #3 will fail within 60 hours. Replace before Friday."*
>
> The breakdown doesn't happen. The order ships on time. The shop owner sleeps.
>
> We are the *kavach* — the protective layer — between the factory and the failure. Just as Ganesh-Kavach is the protective hymn for Lord Ganesh, our software is the protective hymn for the machines that power India's small manufacturers.

---

## File contents (this package)

```
kavach-brand/
├── BRAND-GUIDELINES.md         ← this document
├── 01-logo-svg/                ← master vector files
│   ├── kavach-mark-light.svg
│   ├── kavach-mark-dark.svg
│   ├── kavach-mark-mono-black.svg
│   └── kavach-mark-mono-white.svg
├── 02-logo-png/                ← raster exports at 256, 512, 1024, 2048
├── 03-favicons/                ← square format, 16 to 1024px
├── 04-color-swatches/          ← palette reference
└── 05-lockups/                 ← horizontal + stacked lockups
```

---

## Asset usage cheat-sheet

| Where | Use this file |
|---|---|
| Website header (light mode) | `05-lockups/kavach-lockup-horizontal-light.svg` |
| Website header (dark mode) | `05-lockups/kavach-lockup-horizontal-dark.svg` |
| Browser tab favicon | `03-favicons/favicon-square-light@32.png` |
| iOS / Android app icon | `03-favicons/favicon-square-light@1024.png` |
| Social profile picture | `03-favicons/favicon-square-light@512.png` |
| Business card | `05-lockups/kavach-lockup-horizontal-light@1200.png` |
| Email signature | `05-lockups/kavach-lockup-horizontal-light@600.png` |
| Gateway box laser etching | `01-logo-svg/kavach-mark-mono-black.svg` |
| T-shirt / merchandise | `01-logo-svg/kavach-mark-light.svg` |
| Pitch deck title slide | `05-lockups/kavach-lockup-stacked-light@1200.png` |
| Pitch deck footer | `05-lockups/kavach-lockup-horizontal-light@600.png` |
| Print ad / poster | `01-logo-svg/kavach-mark-light.svg` (vector, scales infinitely) |

---

## Version

- **v1.0** — May 2026 — Initial brand identity locked. Mark: v30 final. Designer brief: this document.

---

*Kavach. Protection layer over your hardware.*
