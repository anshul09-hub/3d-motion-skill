---
name: 3d-motion
description: Makes short stylized 3D motion graphics in Blender that don't look like default AI plastic. One colour family, a clean world, a camera that speeds up and brakes, many objects that each move for a reason, one thing turning into another, and a 2D design layer on top (dots, speed lines, colour-flash hits), with sound on every hit. Works from a reference link or file, or picks the look itself. Can also make a "normal 3D" version for a before/after. Use for "/3d-motion", "3D motion", "3D motion graphics", "3D animation", "3D clip", "make it 3D", "why does my 3D look like plastic", "stylized 3D", "soft 3D".
---

# 3D motion

**Goal:** a stranger stops on it, and a motion designer can't tell it came from a prompt. It looks designed, never
photographed, never like shiny toys.

**What this look is called:** stylized 3D (soft 3D, design-led 3D). Real 3D shapes and light, but everything is repainted in
one palette, the light is dreamy, and flat 2D design sits on top.

`SKILL` below means the folder this file is in. Make one project folder per piece, wherever the person keeps their work.

**Built in code.** The film is modelled, animated and rendered in Blender with Python. An image model may help settle the look
with a still or two; no generated clip goes in the film.

## First run
Check these and set up what is missing yourself, telling the person in one plain line what you are installing. Never send a
beginner off to install things by hand. Ask before anything that costs money or needs an admin password.
- **Blender 5.x** (free). Look in the usual places first. Windows: `winget install BlenderFoundation.Blender`. Mac:
  `brew install --cask blender`. Linux: the official download from blender.org.
- **Python 3.10+** with `pip install opencv-python numpy`, and **ffmpeg**.
- A graphics card helps a lot. `setup()` in `kit.py` picks the fastest one it finds and falls back to the processor. With no
  graphics card, keep the piece to 3-5 seconds and say early that the final render will take hours.

Then render one small still from `example/` (command at the bottom) to prove the setup works.

## Why 3D comes out like plastic
Not the prompt words. Nobody decided these five things, so the software's defaults did:
1. **What happens.** Objects float because nothing gave them a reason to move.
2. **Colour.** Every object got its own colour, or a dark purple void.
3. **Light.** One even light from above, so nothing has a bright side and a dark side.
4. **Camera.** One circle at one speed.
5. **Surface.** One shine setting on everything.

Decide them in that order. A beautiful material can't save a shot where nothing happens.

## Step 1. The look: reference and palette
**Two ways in.** They give a colour or a reference: use it. They say "just make it 3D": pick for them and commit.
- With a reference: measure it, don't eyeball it. Get the video (yt-dlp for a link), pull frames with ffmpeg, and read the real
  colour shares from 5-6 frames (k-means, 5 colours). Read the fast parts frame by frame. Take the *way* it uses colour, light
  and camera. Never copy its characters, logos, words or music: those belong to whoever made it. Design new ones.
- Without one: name three brightness steps of one colour family, a near-white for the world, and one hot accent.
- **The measured rule:** in good work about 90% of every frame is one family in 3 brightness steps, the hot colour stays under
  about 6%, and the background is light or one colour. Shadows are a darker colour of the family, never grey.
- **The accent means one thing.** In the piano example, coral = "this note is playing". If it only decorates, cut it.
- Set `view="Khronos PBR Neutral"` in `setup()`: AgX washes a chosen palette out.

Write `LOOK.md`: the hex list, what the accent means, the reference, three words for the mood.

## Step 2. The shot: event, change, camera
Write `SHOT.md` before any code, half a page:
- **The event, one sentence with a verb and a turn.** "Hammers play a run up a piano, leave it, and open as a flower."
  Write the five ideas anyone would have first, throw them away, then keep going. Dead on arrival: floating shapes, glass balls,
  a product turning, headphones exploding.
- **The reason things move.** Best is one cause that drives picture and sound together (a note, a drop, a click, a fall).
- **One thing becomes another** through its own shape. The hammer already looked like a petal. That is the second people replay.
- **The crowd:** one real object repeated 50-100+ times. Same family, never identical: size +-8%, angle, colour along a ramp,
  and above all *time*. Nothing starts together. 88 good hammers beat 10 different props.
- **Three depths in every frame:** something soft near the lens, the subject sharp, something soft behind.
- **Camera as a sentence:** still, launch, run, whip, brake, drift.

### The camera (what people notice first)
- One path, one clock. `camera_path()` keys; it never stops at a key. Speeds in one shot differ by 10x or more: near still
  before and after, 20-50% of the picture per frame in the whip.
- Get close and go wide while travelling (20-26 mm, centimetres away), longer when holding (45-60 mm).
- It moves because something moved: it follows the wave, it leaves with the hammers.
- Roll leans into the move (3 to 12 degrees), a big roll only in the whip.
- The last second still drifts. A frozen end looks like a crash.
- The transition is a thing passing the lens (strings, a petal), helped by speed lines. No dissolves.

### The surface and the light
- `mat()` never uses one shine value: it drifts across the surface and differs per copy. Bevel every edge. Felt, cloth and
  fruit get real fibres (`fuzz()`), shared by all copies.
- Light like a sunny room: one small warm sun with a clear shadow, one big soft fill in the family colour, one cooler edge from
  behind. Give the shadow something to land on (a pale wall), with blurred leaf shadows across it.
- Objects that carry a palette use `obj=True` and `o.color`, so one material paints the whole ramp.

### The 2D layer (`finish.py`), the part that makes it motion design
| Part | When | Restraint |
|---|---|---|
| `dots` | corners, always on, breathing | never across the subject |
| `streaks` | only while the camera whips, and just before a hit | gone in 6-8 frames |
| `hit` steps 0, 1, 2 | the biggest moment: two-colour flash, spikes on white, spikes gone pale | once in 5 seconds, one frame each |
| `sweep` | the change of scene: the hero's own shape, giant and flat, rises through the lens in 2-3 palette colours and hides the mushy frames | about 7 frames; use your subject's outline, never a plain circle |
| `bloom`, `leak` | always, light from one corner | the subject keeps its dark parts |
| `flecks`, `grain`, `split` | always, barely visible | |

The burst needs a real cut-out: render those frames again with the wall hidden (`MASK=1` in the example, into `qa/mask/`).
The hit is a hard flash. If the piece is for a wide audience, keep it to one and warn the person about flashing lights.

## Step 3. Build, check, and throw out what isn't right
Order matters. Each stage is cheap to fix, the next one isn't.
1. **Grey first:** `grey()` and stills. If the shot is dull in grey, go back to Step 2.
2. **10-12 colour stills** across the whole piece at 50%, 16-24 samples. Look at every one beside the reference. Three or four
   rounds here is normal. **Show the person these stills before the long render:** what they don't like goes now, while it is
   cheap. Their taste decides, not yours.
3. **Moving draft** at 50%, 16 samples, every frame. Then:
   ```
   python SKILL/scripts/check.py sheet <frames> <out.jpg> 6          every frame of the fast parts, not samples
   python SKILL/scripts/check.py speed <camera.json> <out.png> <hits>
   ```
4. **Sound from the same clock** as the picture: each hit time is written by the scene script (`qa/hits.json`) and read by the
   sound script. Real recorded sounds they have the right to use, not beeps made in code. Leave a gap of near silence before the
   biggest hit. You can't hear it the way they do: say so, and ask them to listen.
5. **Final:** 75% size, 40 samples, enlarged to 1080p before the 2D layer. One render at a time.
6. **The check, no mercy.** Any no = fix it before they see it:
   - Freeze any frame: could it be a poster?
   - Cover the subject: do I still know whose palette this is?
   - Any 6 frames in a row that are empty or mush? (Whips go mushy: sharpen the focus there, or cover them with `sweep`.)
   - Does anything move only because it could?
   - Does the end answer the start?
   - Would another AI have made this from the same request?

## Characters and longer films
Possible, and all in code. What worked for a 30-second film with two monsters racing two cars into space:
- One star-shaped skin per head, recomputed every frame from a pose (mouth, smile, squash, bend). Store a `velocity` point
  attribute so Cycles blurs it right.
- Cars: numpy distance fields plus marching cubes give soft clay with real panel lines.
- Put the bake and render code inside a function: a loop variable with the same name as something in a pose breaks the pose.
- Cut the story to the song's beats first, then animate. Render shot by shot and look at each one as it lands.

## The "normal 3D" version (before/after)
Same idea, same length, so the only difference is the direction. See `example/plain.py`: glossy spheres and cylinders, rainbow,
even spacing, everything bobbing together, one orbit at one speed. Don't make it bad on purpose, just leave the five decisions
unmade.

## The example: a piano run that opens into a flower (5 s)
Run from an empty project folder, so `raw/` and `qa/` land there:
```
blender -b -P SKILL/example/bloom.py -- raw 50 16 0.5 0 t@0.4,1.6,3.5,4.5      four stills
blender -b -P SKILL/example/bloom.py -- raw 75 40 0.5 0 0:120:1                 the whole clip
python SKILL/example/post.py raw final                                          the 2D layer
ffmpeg -framerate 24 -i final/%04d.png -pix_fmt yuv420p clip.mp4
blender -b -P SKILL/example/plain.py -- plain all                               the normal 3D version
```
The numbers after `raw` are size in %, samples, motion blur, and 1 for the grey pass. `score.py` holds the timing that the camera,
the hammers and the burst all share. The example is there to learn from. Don't hand people the piano again: make their idea.

## Gotchas (Blender 5.2)
- `shape_key_add` starts at value 1, not 0: unset keys throw geometry across the scene. Set `.value = 0`.
- Objects flying at the camera can swallow the lens and black the frame: push them away from it (see `bloom.py`).
- Render PNGs and assemble with ffmpeg. `shoot()` skips frames that already exist, so a stopped render resumes. Delete old frames
  after you change the scene, or you'll keep looking at the old ones.
- The world lights the scene and is also the background: a Light Path switch makes it bright to the eye and dimmer as light.
- Vertical shots need their own camera `up`. On wet roads, parent lights to the heroes and keep the rim's `specular_factor` near
  .13, or the road fills with white rectangles.
- Paths with spaces: quote them, and pass forward slashes to Blender on Windows.
