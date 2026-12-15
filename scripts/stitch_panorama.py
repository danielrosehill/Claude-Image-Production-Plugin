"""Stitch overlapping photos into one panorama with Hugin + enblend, on Modal CPU. No AI.

    STITCH_IN=<folder of jpgs> modal run stitch_panorama.py --out <folder> [--scale 0.5] [--hfov 56.8] [--only 0,2,4] [--proj 1]

scale  1.0 = full detail, 0.5 = quick test
hfov   one photo's horizontal field of view in degrees: 56.8 = 24 mm-equivalent lens held upright, 71.6 = held sideways (4:3 sensor)
only   photo positions in filename order
proj   Hugin projection: 0 rectilinear (under about 90 degrees), 1 cylindrical, 2 equirectangular
Writes pano.jpg and pano.pto (Hugin project), and prints a log."""
import os, pathlib, subprocess
import modal
app = modal.App("stitch-panorama")
SRC = os.environ.get("STITCH_IN", "/tmp/none")
image = modal.Image.debian_slim(python_version="3.12").apt_install("hugin-tools", "enblend", "enfuse", "libimage-exiftool-perl").pip_install("pillow")
if modal.is_local(): image = image.add_local_dir(SRC, "/in")

@app.function(image=image, cpu=16, memory=49152, timeout=3000, ephemeral_disk=None)
def stitch(scale: float, hfov: float, only: str, proj: int):
    import time
    w = pathlib.Path("/tmp/w"); w.mkdir(); os.chdir(w); log = []
    def sh(*a, **k):
        t = time.time(); r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
        log.append(f"$ {a[0]} ({time.time()-t:.0f}s) rc={r.returncode}\n" + (r.stdout + r.stderr)[-k.get('tail', 350):])
        if r.returncode: raise RuntimeError("\n".join(log))
        return r.stdout
    fs = sorted(pathlib.Path("/in").glob("*.[jJ][pP]*[gG]"))
    if only: fs = [fs[int(i)] for i in only.split(",")]
    sh("pto_gen", "-f", hfov, "-o", "a.pto", *fs)
    sh("cpfind", "--multirow", "--celeste", "-o", "b.pto", "a.pto")       # celeste drops moving clouds
    sh("cpclean", "-o", "c.pto", "b.pto")
    sh("linefind", "-o", "d.pto", "c.pto")
    sh("autooptimiser", "-a", "-m", "-l", "-s", "-o", "e.pto", "d.pto", tail=900)
    sh("pano_modify", f"--projection={proj}", "--fov=AUTO", "--straighten", "--center", f"--canvas={int(scale*100)}%", "--crop=AUTO", "-o", "f.pto", "e.pto", tail=700)
    sh("nona", "-m", "TIFF_m", "-z", "LZW", "-o", "t", "f.pto")
    sh("enblend", "--primary-seam-generator=graphcut", "-o", "pano.tif", *sorted(w.glob("t*.tif")))
    from PIL import Image      # ImageMagick's Debian policy refuses images wider than 16,000 px
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open("pano.tif").convert("RGB"); im.save("pano.jpg", quality=94, subsampling=0)
    sh("exiftool", "-overwrite_original", "-TagsFromFile", fs[0], "-DateTimeOriginal", "-CreateDate", "-OffsetTimeOriginal", "-Make", "-Model", "pano.jpg")
    log.append(f"pano.jpg JPEG {im.width}x{im.height}")
    return pathlib.Path("pano.jpg").read_bytes(), pathlib.Path("f.pto").read_text(), "\n".join(log)

@app.local_entrypoint()
def main(out: str, scale: float = 1.0, hfov: float = 56.8, only: str = "", proj: int = 1):
    j, p, l = stitch.remote(scale, hfov, only, proj)
    o = pathlib.Path(out); o.mkdir(parents=True, exist_ok=True)
    (o / "pano.jpg").write_bytes(j); (o / "pano.pto").write_text(p); print(l)
