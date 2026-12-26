"""The desserts, one for each video channel, and Paws Up!. Usage: gen7.py <outdir> [name ...]

Same wording as gen4.py. Each job is asked for twice, so there is something to choose
from: <name>-1.jpg and <name>-2.jpg. The one chosen goes to photos/<name>.jpg.
"""
import base64, json, os, sys, threading, urllib.request, urllib.error

LOOK = (
    "Shot on a cheap 1990s compact film camera with harsh direct on-camera flash, "
    "like a photo printed in a laminated family restaurant menu. Slightly overexposed, "
    "faint green-yellow colour cast, soft film grain, hard flash shadow behind the plate. "
    "No people, no hands, no text, no lettering, no logos, no watermark."
)
PLATE = "Photograph from above of a white oval diner plate on a red and white checkered tablecloth. "
JOBS = {
    # You know what's really cool?
    "cool": PLATE + "On the plate, exactly in the centre, one single large clear ice cube, just starting to melt, "
        "with a small puddle of water around it. Nothing else on the plate. ",
    # ¿Que la Biblia dice qué? The coin in the mouth of the fish, Matthew 17:27.
    "biblia": PLATE + "On the plate, one golden brown shortbread cookie baked in the simple shape of a whole fish, "
        "seen from the side, with scales pressed into the dough and its mouth open. A single plain gold coin is "
        "held in its mouth. Nothing else on the plate. ",
    # ¿Sabías que esto pasó? Santa Anna's leg, which had a state funeral.
    "sabias": "Photograph from a three-quarter angle above of a white oval diner plate on a red and white checkered "
        "tablecloth. On the plate, one small old-fashioned military riding boot made of dark chocolate, standing "
        "upright under a clear glass dome with a glass knob, like a relic in a museum. Nothing else on the plate. ",
    # Paws Up! Cats steal, dogs chase. The dinner is what was stolen.
    "paws": PLATE + "The plate fills most of the frame. It has been robbed: the food is gone and only a smear of dark red "
        "tomato sauce and a few crumbs are left at its left end. Four large, bold cat paw prints in thick dark red tomato "
        "sauce, each as big as a plum, with one pad and four round toes, walk in a line from the smear across the empty "
        "white plate to its right rim. The prints are the main subject. No cat, no cutlery, nothing else. ",
}

def run(name, n, outdir):
    body = json.dumps({"model": "gpt-image-2", "prompt": JOBS[name] + LOOK, "size": "1024x1024",
                       "quality": "medium", "n": 1, "output_format": "jpeg"}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=body,
        headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=420) as r:
            data = json.load(r)
        path = os.path.join(outdir, "%s-%d.jpg" % (name, n))
        open(path, "wb").write(base64.b64decode(data["data"][0]["b64_json"]))
        print(name, n, "ok", os.path.getsize(path), flush=True)
    except urllib.error.HTTPError as e:
        print(name, n, "HTTP", e.code, e.read().decode()[:300], flush=True)
    except Exception as e:  # noqa: BLE001
        print(name, n, "ERR", repr(e)[:300], flush=True)

if __name__ == "__main__":
    outdir = sys.argv[1]; names = sys.argv[2:] or list(JOBS)
    ts = [threading.Thread(target=run, args=(name, n, outdir)) for name in names for n in (1, 2)]
    [t.start() for t in ts]; [t.join() for t in ts]
