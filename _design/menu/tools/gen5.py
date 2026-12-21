"""The avatar for the GitHub organisation: the house dish, alone. Usage: gen5.py <outdir> [name ...]

Each job is asked for twice, so there is something to choose from: <name>-1.jpg and <name>-2.jpg.

The dish is not described from nothing. The model is shown the plate in the dining room photo
(photos/room-slice.jpg) and the pie in the family snapshot of the kitchen page, and is asked for
that same food.
"""
import base64, json, os, subprocess, sys, tempfile, threading

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PLATE = os.path.join(HERE, "../photos/room-slice.jpg")
SNAPSHOT = os.path.join(HERE, "../../../assets/kitchen/serve.webp")
PIE = (620, 540, 1440, 880)       # the part of the snapshot with the pie and two served slices

LOOK = (
    "Shot on a cheap 1990s compact film camera with harsh direct on-camera flash, "
    "like a photo printed in a laminated family restaurant menu. Slightly overexposed, "
    "faint green-yellow colour cast, soft film grain, hard flash shadow behind the plate. "
    "No people, no hands, no text, no lettering, no logos, no watermark."
)
SAME = (
    "The two images show the house dish of a family restaurant, a lasagna pizza: on a plate in "
    "the dining room, and as a whole pie in a pan with slices served from it. Make a new "
    "photograph of that same food, in the same restaurant. "
)
DISH = (
    "one portion of that lasagna pizza, served straight on the plate: a soft, saucy block of hot "
    "baked lasagna that slumps and melts, wide pasta sheets with ruffled edges, deep red tomato "
    "sauce running out around it, melted mozzarella dripping down its sides, and on top a pizza "
    "top of browned mozzarella and pepperoni slices. No raised bread crust"
)
JOBS = {
    # Seen the way a diner sees it. The layers face the camera so they read when small.
    "avatar-side": "Close-up photograph from a three-quarter angle of a white round diner plate on a red and "
        "white checkered tablecloth. The plate is in the exact centre of the square frame and fills most of "
        "it. On the plate, " + DISH + ", its layered side turned towards the camera. Nothing else on the "
        "plate or the table. Behind the table, dark and out of focus, an empty wood-panelled restaurant. ",
    # Seen from above: a white disc on the checks, the most legible shape at twenty pixels.
    "avatar-top": "Photograph from directly above of a white round diner plate on a red and white checkered "
        "tablecloth. The plate is in the exact centre of the square frame and fills most of it. On the plate, "
        + DISH + ". From above the pizza top is in the middle, and the ruffled edges of the pasta layers and "
        "the sauce spread out around it. Nothing else on the plate or the table. ",
}

def run(name, n, pie, outdir):
    cmd = ["curl", "-s", "-m", "420", "https://api.openai.com/v1/images/edits", "-H", "@-",
           "-F", "model=gpt-image-2", "-F", "image[]=@" + PLATE, "-F", "image[]=@" + pie,
           "--form-string", "prompt=" + SAME + JOBS[name] + LOOK, "-F", "size=1024x1024",
           "-F", "quality=medium", "-F", "output_format=jpeg"]
    # The key goes in on standard input, so that it is never on a command line.
    out = subprocess.run(cmd, input="Authorization: Bearer " + os.environ["OPENAI_API_KEY"] + "\n",
                         capture_output=True, text=True).stdout
    try:
        data = json.loads(out)
        path = os.path.join(outdir, "%s-%d.jpg" % (name, n))
        open(path, "wb").write(base64.b64decode(data["data"][0]["b64_json"]))
        print(name, n, "ok", os.path.getsize(path), flush=True)
    except (ValueError, KeyError):
        print(name, n, "FAIL", out[:300], flush=True)

if __name__ == "__main__":
    outdir = sys.argv[1]; names = sys.argv[2:] or list(JOBS)
    with tempfile.TemporaryDirectory() as tmp:
        pie = os.path.join(tmp, "pie.png")
        Image.open(SNAPSHOT).convert("RGB").crop(PIE).save(pie)
        ts = [threading.Thread(target=run, args=(name, n, pie, outdir)) for name in names for n in (1, 2)]
        [t.start() for t in ts]; [t.join() for t in ts]
