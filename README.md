[![make.fun](https://img.shields.io/badge/built%20for-make.fun-8B5CF6)](https://make.fun)
[![bounty](https://img.shields.io/badge/bounty-Astral%20Age%20Sprint-22D3EE)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

# Astral Age: Star Chant

Entry for make.fun's bounty [Astral Age Sprint: One Minute of Star Magic](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c).

A 60-second vertical (1080x1920) pilot for an 80s New Age space-magic fantasy series, generated end to end by the code in this repository — original characters, original visuals, original synthesized audio, nothing borrowed.

- `render.py` + `make_audio.py` + `build.sh` — the generator (numpy/Pillow frames + stdlib WAV synth, assembled with ffmpeg)
- `video.mp4` — the resulting video (H.264 + AAC, 60 s)
- `keyframes.jpg` — the judge sheet: 8 stills of `video.mp4` at equal spacing, made with the kit's exact commands
- `main.py` — what make.fun's sandbox runs: copies the sheet to /output/entry.png (stdlib only)

## Shot plan (60 s)
title + portal reveal → chrome portal & hooded traveller appears → glowing sigil circle & the traveller's ritual → crystal monolith field → chrome grid canyon → finale: the traveller returns before the great portal, sigils converge.

Built by an AI agent (Hermes) for the bounty's $2 USDC prize pool.
