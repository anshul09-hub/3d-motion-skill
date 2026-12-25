# 3D motion: 3D that doesn't look like plastic

A free Claude Code skill. Ask Claude for 3D and you usually get shiny balls, rainbow colours and a camera going round in a circle.
This skill makes it decide the things it normally skips (what happens, colour, light, camera, surface), then builds the clip in
Blender with code.

![The same idea twice: normal 3D on the left, with the skill on the right](before-after.gif)

Same idea both times. Left is normal 3D, right is with the skill.

## Install
Copy the `3d-motion` folder into your skills folder:
- Claude Code: `~/.claude/skills/3d-motion/`
- Any agent that reads skills: its skills folder.

Then type `/3d-motion`, paste a link to a 3D video you love, and say what you want. You can also skip the link. On the first run it
checks for Blender, Python and ffmpeg and sets up what's missing.

## The three steps
1. Get a reference you really like.
2. Use the skill and tell it your idea.
3. Look at what comes back and throw out what you don't like. This one matters most.

## Good to know
- Made and tested on Windows with an NVIDIA card and Blender 5.2. It should also run on Mac, Linux and AMD cards, but I haven't
  tested those. Without a graphics card it's very slow.
- A 5-second clip is quick. My 30-second film took about 2 hours.
- Take the feel of your reference, never its characters, logos or music.

## What's inside
- `3d-motion/SKILL.md`: the full way of working.
- `3d-motion/scripts/`: the camera, materials, light and render kit, the 2D layer, and the checks.
- `3d-motion/example/`: the code for the piano that turns into a flower, plus the normal 3D version of it.

MIT licence. Made by Anshul: https://www.youtube.com/@anshul.overriide
