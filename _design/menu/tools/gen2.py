"""Second batch: tablecloth, six more dishes, two edits of the room. Usage: gen2.py <outdir> [name ...]"""
import base64, json, os, subprocess, sys, threading, urllib.request, urllib.error

KEY = os.environ["OPENAI_API_KEY"]
LOOK = (
    "Shot on a cheap 1990s compact film camera with harsh direct on-camera flash, "
    "like a photo printed in a laminated family restaurant menu. Slightly overexposed, "
    "faint green-yellow colour cast, soft film grain, hard flash shadow behind the plate. "
    "No people, no hands, no text, no lettering, no logos, no watermark."
)
PLATE = "Photograph from above of a white oval diner plate on a red and white checkered tablecloth. "

GEN = {
    "cloth": ("1536x2304", "medium",
        "Photograph looking straight down at a restaurant table that is completely covered by a "
        "red and white checkered cotton tablecloth, classic gingham with woven checks. The cloth "
        "fills the entire frame from edge to edge, the frame shows an area about half a metre "
        "wide, no table edge is visible. The cloth lies flat with faint square crease lines from "
        "having been folded, a few stray crumbs, and one faint dried water ring from a glass. "
        "Nothing else is on it: no plate, no cutlery, no glass, no napkin, no objects at all. "
        "Harsh direct on-camera flash from a cheap 1990s compact film camera: a bright hotspot "
        "in the centre that falls off to clearly darker corners, faint green-yellow colour cast, "
        "soft film grain. No people, no hands, no text, no lettering, no logos, no watermark."),
    "chat": ("1024x1024", "medium", PLATE +
        "On the plate, two plain white paper cups lying on their sides at opposite ends of the "
        "plate, joined bottom to bottom by one taut white string, like a children's tin can "
        "telephone. The open mouths of the cups face away from each other. " + LOOK),
    "journal": ("1024x1024", "medium",
        "Photograph from a three-quarter angle above of a white oval diner plate on a red and "
        "white checkered tablecloth. The plate is empty except for one single thin breadstick "
        "standing perfectly upright on its end in the exact centre of the plate, balanced with "
        "nothing holding it, casting one thin hard shadow across the plate. " + LOOK),
    "stash": ("1024x1024", "medium", PLATE +
        "On the plate, a perfectly square neat stack of four identical small flat parcels "
        "wrapped in aluminium foil, each with one strip of blank beige masking tape across it "
        "as a label with nothing written on it. " + LOOK),
    "hr": ("1024x1024", "medium", PLATE +
        "On the plate, exactly in the centre, one chrome hotel reception desk bell with a round "
        "black base, the kind you tap to call for service. Nothing else on the plate. " + LOOK),
    "lethal": ("1024x1024", "medium",
        "Photograph from above of a white oval diner plate placed upside down, face down, on a "
        "red and white checkered tablecloth, showing only its unglazed foot ring and underside. "
        "A clean knife and fork lie side by side on top of the upturned plate. " + LOOK),
    "chef": ("1024x1024", "medium", PLATE +
        "On the plate, standing upright in the centre, one tall white pleated chef's hat, a "
        "toque, slightly slumped, as if left behind. Nothing else on the plate. " + LOOK),
}

SAME = ("This is the same photograph. Keep the camera position, framing, room, walls, pictures, "
        "sconces, tablecloths, plate, slice of food, lighting, flash, colour cast and film grain "
        "exactly as they are. Change only this: ")
EDIT = {
    "room2": ("room.jpg", "1536x1024", SAME +
        "the wooden chair at the nearest table, directly behind the plate, has been turned "
        "around so that its seat faces the camera, and pulled back from the table, as if someone "
        "just stood up from it. Every other chair stays pushed in, untouched. No people."),
    "room3": ("room.jpg", "1536x1024", SAME +
        "every chair in the room has been turned around to face the camera, with its seat "
        "towards the viewer, including the chair at the nearest table. The chairs are empty. "
        "No people."),
}


def gen(name, outdir):
    size, quality, prompt = GEN[name]
    body = json.dumps({"model": "gpt-image-2", "prompt": prompt, "size": size,
                       "quality": quality, "n": 1, "output_format": "jpeg"}).encode()
    req = urllib.request.Request(
        "https://api.openai.com/v1/images/generations", data=body,
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=420) as r:
            data = json.load(r)
        save(name, outdir, data)
    except urllib.error.HTTPError as e:
        print(name, "HTTP", e.code, e.read().decode()[:400], flush=True)
    except Exception as e:  # noqa: BLE001
        print(name, "ERR", repr(e)[:300], flush=True)


def edit(name, outdir):
    src, size, prompt = EDIT[name]
    for extra in (["-F", "input_fidelity=high"], []):
        cmd = ["curl", "-s", "-m", "420", "https://api.openai.com/v1/images/edits",
               "-H", "Authorization: Bearer " + KEY,
               "-F", "model=gpt-image-2", "-F", "image=@" + os.path.join(outdir, src),
               "--form-string", "prompt=" + prompt, "-F", "size=" + size,
               "-F", "quality=medium", "-F", "output_format=jpeg"] + extra
        out = subprocess.run(cmd, capture_output=True, text=True).stdout
        try:
            data = json.loads(out)
        except ValueError:
            print(name, "BAD", out[:300], flush=True)
            return
        if "data" in data:
            save(name, outdir, data)
            return
        print(name, "retry" if extra else "FAIL", json.dumps(data)[:400], flush=True)


def save(name, outdir, data):
    path = os.path.join(outdir, name + ".jpg")
    with open(path, "wb") as f:
        f.write(base64.b64decode(data["data"][0]["b64_json"]))
    print(name, "ok", os.path.getsize(path), json.dumps(data.get("usage", {})), flush=True)


if __name__ == "__main__":
    outdir = sys.argv[1]
    names = sys.argv[2:] or list(GEN) + list(EDIT)
    threads = [threading.Thread(target=gen if n in GEN else edit, args=(n, outdir)) for n in names]
    [t.start() for t in threads]
    [t.join() for t in threads]
