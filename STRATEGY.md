# Strategy — Draw the Cutest Puppy

The judge is an AI model that compares two puppy images at first glance and
picks the cuter one, so the whole strategy is: maximise instant "awww" on a
first glance, at 1024x1024, with nothing but code-drawn shapes.

## What makes a puppy cute at first glance

- **Huge eyes, low on the face.** Big round dark eyes with white sparkle
  highlights are the single strongest cute signal; the eyes sit slightly
  below the face centre so the head reads as a baby's.
- **A big round head with floppy ears.** One large soft cream circle for
  the head, long brown ears drooping down both sides, and a little forehead
  patch for character.
- **A tiny pink nose, a "w" smile and a peeking tongue.** The nose is small
  relative to the face; the smile and tongue add playfulness without clutter.
- **Warm, soft colours.** Cream fur, warm browns, peach background, rosy
  blush cheeks, one red bow as a single accent so the eye has somewhere to
  land. No harsh lines, no dark background.
- **Clean composition.** The puppy fills the frame, the face area is kept
  free of background decoration, and only two small hearts float in the
  corners so the first glance lands on the face, not on clutter.

## Implementation

`main.py` is pure Python standard library: a small `Canvas` class with
alpha-blended circles, ellipses, rotated ellipses, polygons and arc strokes,
plus a hand-rolled PNG encoder (zlib + struct). The output is deterministic
(fixed random seed), 1024x1024, and well under the 1 MiB cap. It writes only
`/output/entry.png`, uses no network, and runs with `python3 main.py`.
