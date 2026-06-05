# Kavach brand integration notes

## What changed

The entire frontend has been rebranded from "DRISHTI" to **kavach** with a clean
black, white, and gray palette. Ember orange is the only color — reserved strictly
for alerts and the mark's tilak/laddu accents.

## Color palette

| Token | Hex | Usage |
|-------|-----|-------|
| `ink` | `#111111` | Primary text, dark backgrounds (nav bar), buttons |
| `white` | `#FFFFFF` | Page backgrounds, surfaces |
| `gray-50` to `gray-900` | Neutral scale | All shades — text, borders, elevated surfaces |
| `ember` | `#C2410C` | Alerts, error states, tilak lines, laddu dot ONLY |

**No green anywhere.** All status indicators use black/gray + ember orange.

## Logo treatment

- **KavachMark**: SVG mark in black (light mode) or white (dark mode), ember accent for tilak + laddu
- **KavachLockup**: Mark sits inside a white rounded-top-left box, "kavach" wordmark outside. On dark backgrounds, the box is white with black mark strokes. On light backgrounds, the box is black with white mark strokes.

## Typography

- **Headings**: Geist Sans / Inter, 500–600 weight, sentence case
- **Body**: Inter, 400 weight, 16px base, line-height 1.7
- **Wordmark**: JetBrains Mono, 500 weight, always lowercase "kavach"
- **Metrics/numbers**: JetBrains Mono — ALL numbers in the UI
- **Labels**: JetBrains Mono, 10–11px, UPPERCASE, letter-spacing 0.18em

## Dark mode

- Background: `#111111`
- Surface: `#171717`
- Elevated: `#262626`
- Text: `#FAFAFA`
- Borders: `rgba(255, 255, 255, 0.08)`
- Ember orange stays the same in both themes

## Critical rules

1. No green anywhere — black, white, grays only
2. Ember orange is for alerts and the KavachMark tilak/laddu only
3. Wordmark "kavach" is always lowercase, always JetBrains Mono
4. All numbers render in JetBrains Mono
5. Do not modify KavachMark SVG paths — they are locked
