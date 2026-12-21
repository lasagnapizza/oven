"""Generate images with the OpenAI images API. Usage: gen.py <outdir> [name ...]"""
import base64, json, os, sys, threading, urllib.request, urllib.error

LOOK = (
    "Shot on a cheap 1990s compact film camera with harsh direct on-camera flash, "
    "like a photo printed in a laminated family restaurant menu. Slightly overexposed, "
    "faint green-yellow colour cast, soft film grain, hard flash shadow behind the plate. "
    "No people, no hands, no text, no lettering, no logos, no watermark."
)

JOBS = {
    "room": ("1536x1024", "medium",
        "Wide photograph of an empty Italian-American family restaurant at night, closed, "
        "seen from the doorway. Dark wood panelled walls with brass wall sconces glowing, "
        "red checkered tablecloths, every chair pushed in neatly except one chair at the "
        "centre table that is pulled out and turned to face the camera. On that table, one "
        "white plate holding a single wedge-shaped slice of food that is pizza on top and "
        "stacked lasagna layers on its cut side. Nothing else on any table. " + LOOK),
    "tangle": ("1024x1024", "medium",
        "Overhead photograph of a white oval diner plate on a red checkered tablecloth. On it, "
        "plain spaghetti that is visibly one single unbroken noodle, coiled in a loose neat "
        "spiral, with one end of the noodle running off the plate and out of the frame. One "
        "strand in the coil is bright red like sewing thread. No sauce. " + LOOK),
    "quotes": ("1024x1024", "medium",
        "Overhead photograph of a white oval diner plate on a red checkered tablecloth. On it, "
        "one fortune cookie cracked open, with a long blank white paper slip coming out of it, "
        "far too long, trailing across the plate and off the table edge. " + LOOK),
    "reader": ("1024x1024", "medium",
        "Overhead photograph of a white bowl of clear broth alphabet soup on a red checkered "
        "tablecloth. The pasta letters are not scattered: they float in perfectly straight, "
        "evenly spaced horizontal rows like lines of typed text on a page, with one shorter "
        "row like a heading. The letters are too small and soft to read. " + LOOK),
    "paste": ("1024x1024", "medium",
        "Overhead photograph of a white oval diner plate on a red checkered tablecloth. On it, "
        "a perfectly smooth flat rectangle of plain red tomato paste, sharp square corners, "
        "like a sheet of paper made of paste, with a single basil leaf placed exactly in its "
        "centre. " + LOOK),
    "evidence": ("1024x1024", "medium",
        "Top-down forensic evidence photograph on a brushed stainless steel table. A clear "
        "zip evidence bag containing one wedge-shaped slice of food that is pizza on top and "
        "stacked lasagna layers on its cut side. Beside it an L-shaped black and white "
        "photographic scale ruler with tick marks but no numbers, and a blank yellow sticker. "
        "Harsh direct flash, neutral colour, sharp, clinical, slight vignette. No people, no "
        "hands, no text, no lettering, no logos, no watermark."),
}


def run(name, outdir):
    size, quality, prompt = JOBS[name]
    body = json.dumps({"model": "gpt-image-2", "prompt": prompt, "size": size,
                       "quality": quality, "n": 1, "output_format": "jpeg"}).encode()
    req = urllib.request.Request(
        "https://api.openai.com/v1/images/generations", data=body,
        headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
                 "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.load(r)
        path = os.path.join(outdir, name + ".jpg")
        with open(path, "wb") as f:
            f.write(base64.b64decode(data["data"][0]["b64_json"]))
        print(name, "ok", os.path.getsize(path), json.dumps(data.get("usage", {})), flush=True)
    except urllib.error.HTTPError as e:
        print(name, "HTTP", e.code, e.read().decode()[:400], flush=True)
    except Exception as e:  # noqa: BLE001
        print(name, "ERR", repr(e)[:300], flush=True)


if __name__ == "__main__":
    outdir = sys.argv[1]
    names = sys.argv[2:] or list(JOBS)
    threads = [threading.Thread(target=run, args=(n, outdir)) for n in names]
    [t.start() for t in threads]
    [t.join() for t in threads]
