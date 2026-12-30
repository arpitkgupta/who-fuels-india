# How it looks

Night. India is a light in the middle, and each country that sells it fuel is a line of light running in. Switch a country
off and its line goes dark, India dims, and then the other lines widen to make up for it.

Two other ideas were tried with the same figures: pipes joining into one, and 365 dots for the days of a year.

## The first screen

- Words on the left, the picture on the right. On a narrow screen, words first and the picture under them.
- One big sentence. Before a click it asks "Who fuels India?". After one it says what India lost, in **days of imports**.
- A line's width is the amount: 130 days is always drawn ten times as wide as 13. The day count is written beside every country,
  because widths at different angles are hard to compare by eye.
- The nine largest sellers have their own line. The rest share one, which can't be switched off.
- The lines are not a map. Countries are placed by size, largest at the upper left, then clockwise.
- The movement has two parts: the loss (0.7 seconds), a short pause, then the others growing (1.2 seconds). The pause matters:
  it's when the loss is felt.
- With reduced motion set, the end state shows at once.

## Colours

| Name | Value | Use |
|---|---|---|
| `--night` | `#0a1230` | the background, everywhere |
| `--text` | `#eef0fa` | words |
| `--quiet` | `#b4bcdf` | sources, notes, second lines |
| `--dark-line` | `#7580ae` | a country that is off; axes and grid lines |
| `--light` | `#ffb545` | fuel India buys now; the one figure or line that matters |
| `--strain` | `#ff6b3d` | extra fuel the others would have to sell |
| `--glow` | `#fff3d6` | India itself |

`--light` and `--strain` stay apart for colour-blind readers (difference 11.6; 8 is the aim). Even so, colour never works alone:
extra amounts are written as "+28 days", and a country that is off is dotted, crossed out and says "off". In the story's charts one
line is `--light` and the others are `--quiet` or `--dark-line`, each with its name at its end.

## Type and spacing

Red Hat Display, served with the site. Big sentence: 32 to 64 pixels, weight 800, lines close together. Text: 16 to 20 pixels, weight
500, at most 60 characters a line. Nothing under 13 pixels. Side margins are 4% of the screen, and the space between story parts is large enough
that only one is read at a time.

## Not on this site

Boxes around figures, rows of figures, cards, grey panels, chart legends in a corner, and icons as decoration.
