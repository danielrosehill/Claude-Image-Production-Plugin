---
name: stitch-panorama
description: Stitch overlapping photos, such as high-resolution phone stills, into one large panorama for print. Hugin on Modal, no AI.
---

# Stitch a panorama

Use on "stitch these photos", "make a panorama from these", "join these overlapping photos", and when a phone's
panorama mode isn't sharp enough to print. Sixteen 50 MP phone stills gave a 17,240 x 6,932 px picture, about
3.5 times as wide as the same phone's panorama mode (5,136 px).

Not for photos of one scene on different days (`image-osint:change-over-time`).

## 1. Load your settings

Find the data folder: `$IMAGE_PRODUCTION_HOME`, `$CLAUDE_USER_DATA/image-production/`, then
`~/.claude-user-data/image-production/`. Read `profile.env` (`MODAL_PROFILE`) and `stitch-panorama.md` if they exist.
They win over the defaults below. With no profile, use the active Modal profile.

## 2. If the photos aren't taken yet

Tell the user:

- High-resolution mode (50 MP or similar) on the main 1x lens, not the ultra-wide.
- Phone upright. Sweep in one direction, overlapping each shot by 40% or more. Extra shots do no harm.
- Keep the phone in one spot and pivot around it, on a tripod if possible. Moving it causes small steps in nearby objects.
- Shoot the whole sweep in under a minute, so clouds and shadows match. Sun behind you if possible.
- Don't edit or delete any before they are copied.

## 3. Collect the originals

Get the files from the phone or camera (over ADB: `adb pull /sdcard/DCIM/Camera/<file>`), not from a cloud library that may
have recompressed them. Put only this sweep in an empty folder: the script takes every JPEG in it, in filename order. Check
sizes and lens with `exiftool -T -FileName -ImageSize -FocalLengthIn35mmFormat *.jpg`, then make a small contact sheet and
look at it, to confirm it is one sweep with overlap.

## 4. Stitch

The script is `scripts/stitch_panorama.py` in this plugin. If `${CLAUDE_PLUGIN_ROOT}` is unset, clone
`https://github.com/danielrosehill/Claude-Image-Production-Plugin`. It needs the `modal` CLI, logged in.

```bash
STITCH_IN=<folder> modal run scripts/stitch_panorama.py --out <out> --scale 0.5   # test
STITCH_IN=<folder> modal run scripts/stitch_panorama.py --out <out> --scale 1.0   # full detail
```

Prefix with `MODAL_PROFILE=<profile>` if the profile sets one. Set `--hfov` for other lenses (the script's header explains
it). Sixteen 50 MP photos take about 5 minutes at full detail on 16 CPUs.

## 5. Check it

- Look at the whole picture at about 2,000 px wide, then at full-size crops: where photos join, straight edges on near
  buildings, and the subjects that matter.
- Report faults plainly, and **let the user decide** whether they matter. Small steps on a near building can be
  invisible at normal viewing distance.
- If the faults are real: drop the odd shots with `--only`, or reshoot from a fixed point.

## 6. Print or share

- Keep `pano.jpg` untouched and edit a copy.
- Dots per inch = pixel width / print width in inches. At 120 cm, 14,173 px is 300 dpi.
- Labels placed on an older photo of the same view must be moved: match features around each label between the two
  photos (SIFT plus a local affine fit), then check every one by eye.

## Gotchas

- ImageMagick on Debian and Ubuntu refuses images wider than 16,000 px. The script saves with Pillow, which needs
  `Image.MAX_IMAGE_PIXELS = None` at this size.
- Typst refuses images wider than 16,384 px. Place a resized copy.
- The Google Photos API can't add to albums made in the Photos app. Upload by API, then add to the album in the browser
  (`google-photos:browser-actions`).

## Data storage

Reads `profile.env` and `stitch-panorama.md` from the data folder. Writes nothing there.
