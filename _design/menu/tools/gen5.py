"""The avatar for the GitHub organisation: the house dish, alone. Usage: gen5.py <outdir> [name ...]

Each job is asked for twice, so there is something to choose from: <name>-1.jpg and <name>-2.jpg.
"""
import base64, json, os, sys, threading, urllib.request, urllib.error

LOOK = (
    "Shot on a cheap 1990s compact film camera with harsh direct on-camera flash, "
    "like a photo printed in a laminated family restaurant menu. Slightly overexposed, "
    "faint green-yellow colour cast, soft film grain, hard flash shadow behind the plate. "
    "No people, no hands, no text, no lettering, no logos, no watermark."
)
SLICE = (
    "one single wedge-shaped slice of food that is pepperoni pizza on top and stacked lasagna "
    "layers on its cut side"
)
JOBS = {
    # Seen the way a diner sees it. The cut side faces the camera so the layers read when small.
    "avatar-side": "Close-up photograph from a three-quarter angle of a white round diner plate on a red and "
        "white checkered tablecloth. The plate is in the exact centre of the square frame and fills most of "
        "it. On the plate, " + SLICE + ", the cut side turned towards the camera. Nothing else on the plate "
        "or the table. Behind the table, dark and out of focus, an empty wood-panelled restaurant. ",
    # Seen from above: a white disc on the checks, the most legible shape at twenty pixels.
    "avatar-top": "Photograph from directly above of a white round diner plate on a red and white checkered "
        "tablecloth. The plate is in the exact centre of the square frame and fills most of it. On the plate, "
        + SLICE + ", lying on its side so that both the pizza top and the lasagna layers can be seen. "
        "Nothing else on the plate or the table. ",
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
        print(name, n, "ok", os.path.getsize(path), data.get("usage", {}).get("output_tokens"), flush=True)
    except urllib.error.HTTPError as e:
        print(name, n, "HTTP", e.code, e.read().decode()[:300], flush=True)
    except Exception as e:  # noqa: BLE001
        print(name, n, "ERR", repr(e)[:300], flush=True)

if __name__ == "__main__":
    outdir = sys.argv[1]; names = sys.argv[2:] or list(JOBS)
    ts = [threading.Thread(target=run, args=(name, n, outdir)) for name in names for n in (1, 2)]
    [t.start() for t in ts]; [t.join() for t in ts]
