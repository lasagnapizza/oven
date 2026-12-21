"""Third batch: dishes for the three-course menu. Usage: gen4.py <outdir> [name ...]"""
import base64, json, os, sys, threading, urllib.request, urllib.error

LOOK = (
    "Shot on a cheap 1990s compact film camera with harsh direct on-camera flash, "
    "like a photo printed in a laminated family restaurant menu. Slightly overexposed, "
    "faint green-yellow colour cast, soft film grain, hard flash shadow behind the plate. "
    "No people, no hands, no text, no lettering, no logos, no watermark."
)
PLATE = "Photograph from above of a white oval diner plate on a red and white checkered tablecloth. "
JOBS = {
    "teresa": PLATE + "On the plate, a closed black restaurant bill folder with one blank white paper receipt "
        "sticking out of it, and beside the folder three neat stacks of coins sorted by size. ",
    "bridges": "Photograph from above of two white oval diner plates side by side on a red and white checkered "
        "tablecloth, a hand's width apart. A small arched bridge built from dry lasagna sheets and breadsticks "
        "spans the gap from one plate to the other. The plates are otherwise empty. ",
    "bramwell": PLATE + "On the plate, star-shaped butter cookies in one straight row: four whole stars and then "
        "one star cut cleanly in half, with its other half missing. Nothing else on the plate. ",
    "siesta": PLATE + "On the plate, one large square ravioli lying flat as if asleep in bed: a white cloth napkin "
        "is folded over it like a blanket, tucked in neatly, and one end of the ravioli rests on a smaller "
        "ravioli like a pillow. ",
    "atiendalo": PLATE + "On the plate, exactly in the centre, a metal receipt spike standing upright on its round "
        "base, with a thick stack of blank white paper slips impaled on it. Nothing else on the plate. ",
    "cloud": PLATE + "On the plate, one large white meringue shaped like a puffy cumulus cloud. Beside the plate on "
        "the tablecloth lies a wooden ruler with tick marks but no numbers, lined up as if measuring the cloud. ",
    "gems": PLATE + "On the plate, seven red hard candies shaped like cut gemstones in one perfectly straight, "
        "evenly spaced row. The last candy at the right end is still twisted in its clear cellophane wrapper; "
        "the others are unwrapped. ",
    "dog": "Photograph from above of a red and white checkered tablecloth set for one diner, but where the plate "
        "should be there is a stainless steel dog bowl filled with dry dog kibble. A folded white cloth napkin "
        "with a fork lies to its left and a knife to its right, set properly. ",
    "mood": PLATE + "On the plate, small sugar cubes arranged in a tidy grid of seven columns and five rows like a "
        "calendar month. Each cube is dyed one flat muted colour: pale yellow, pink, pale blue, grey or soft "
        "green, in no pattern. One position in the grid is empty. ",
    "beats": PLATE + "On the plate, green olives set out on a perfect grid of four rows of four positions. About "
        "half of the positions are empty, so the olives form a pattern like the lit steps of a drum machine. "
        "Nothing else on the plate. ",
    "journalcli": "Photograph from a three-quarter angle above of a white oval diner plate on a red and white "
        "checkered tablecloth. The plate is empty except for one single thin breadstick lying flat and "
        "perfectly horizontal near the lower edge of the plate, like an underscore. ",
    "mirror": PLATE + "On the plate, exactly in the centre, one small round frameless mirror lying flat, reflecting "
        "the camera flash as a hard white glare. Nothing else on the plate. ",
}

def run(name, outdir):
    body = json.dumps({"model": "gpt-image-2", "prompt": JOBS[name] + LOOK, "size": "1024x1024",
                       "quality": "medium", "n": 1, "output_format": "jpeg"}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=body,
        headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=420) as r:
            data = json.load(r)
        path = os.path.join(outdir, name + ".jpg")
        open(path, "wb").write(base64.b64decode(data["data"][0]["b64_json"]))
        print(name, "ok", os.path.getsize(path), data.get("usage", {}).get("output_tokens"), flush=True)
    except urllib.error.HTTPError as e:
        print(name, "HTTP", e.code, e.read().decode()[:300], flush=True)
    except Exception as e:  # noqa: BLE001
        print(name, "ERR", repr(e)[:300], flush=True)

if __name__ == "__main__":
    outdir = sys.argv[1]; names = sys.argv[2:] or list(JOBS)
    ts = [threading.Thread(target=run, args=(n, outdir)) for n in names]
    [t.start() for t in ts]; [t.join() for t in ts]
