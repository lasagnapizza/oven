"""Blank laminated menu card, cut out. Usage: gen3.py <outdir> <name> <mode>"""
import base64, json, os, sys, urllib.request, urllib.error
CARD = (
    "Top-down photograph of one blank laminated restaurant menu card{where}. The card is a tall "
    "portrait rectangle that fills the frame almost to its edges, perfectly straight and "
    "axis-aligned, lying flat, seen exactly from above with no perspective at all, like a flatbed "
    "scan. Cream off-white paper, slightly yellowed with age, printed with only a border: one red "
    "line close to the edge and one thinner dark green line just inside it, running all the way "
    "around the card. Apart from that border the paper is completely blank: no text, no lettering, "
    "no logo, no ornament, no pictures. The paper is sealed in clear glossy lamination with a "
    "narrow sealed plastic rim and rounded corners. The lamination is worn from years of use: fine "
    "scratches, a few greasy fingerprints, a faint ring stain near the bottom, one corner slightly "
    "dog-eared. Harsh direct on-camera flash from a cheap 1990s compact film camera: one bright "
    "specular glare hotspot on the plastic near the top right corner, faint green-yellow colour "
    "cast, soft film grain, slightly darker towards the edges of the card. No shadow, no table, "
    "no people, no hands.")
outdir, name, mode = sys.argv[1:4]
body = {"model": "gpt-image-2", "size": "1280x2304", "quality": "high", "n": 1}
if mode == "transparent":
    body.update(prompt=CARD.format(where=", cut out on a fully transparent background"), background="transparent", output_format="png")
else:
    body.update(prompt=CARD.format(where=" on a perfectly flat, uniform, pure saturated blue background"), output_format="png")
req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=json.dumps(body).encode(),
    headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"], "Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=560) as r:
        data = json.load(r)
    path = os.path.join(outdir, name + ".png")
    open(path, "wb").write(base64.b64decode(data["data"][0]["b64_json"]))
    print(name, "ok", os.path.getsize(path), json.dumps(data.get("usage", {})))
except urllib.error.HTTPError as e:
    print(name, "HTTP", e.code, e.read().decode()[:500])
