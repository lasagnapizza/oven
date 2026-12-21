"""The dining room again: a slice that reads as lasagna, and one change at a time.

Usage: gen6.py <photos> <job> <outdir> [n]

Asks for n takes (two when left out) of one edit and writes them to <outdir> as <job>-1.png and
so on. Look at them, pick one, and save it in <photos> as room-<job>.jpg at high quality. Then the
next job can be asked for, in this order, and room.py puts the photos together:

  slice   the food on the plate, from room0.jpg, made to look like the pie in the family snapshot
  gone    the front chair taken away, from room0.jpg
  chair   that chair pulled out, drawn into the room without it

These replace the two edits of the room in gen2.py. Those were edits of the whole photo, and the
whole photo came back different. Here the model only ever sees a close-up of the part that
changes, and room.py keeps only the change. See room.py for why and how.
"""
import base64, json, os, subprocess, sys, tempfile, threading

import cv2
import numpy as np

from room import CLOSE, WIDE, build

KEEP = (
    "Keep everything exactly as it is: the camera position, the framing, every table and "
    "tablecloth, every chair that is there now, the plate, the carpet, the wall, the lighting, "
    "the hard flash shadow, the colour cast and the film grain. "
)
NOBODY = "No people, no hands, no cutlery, no text, nothing else added."
SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../assets/kitchen/serve.webp")
DISH = (620, 540, 1440, 880)      # the part of the family snapshot with the pie and two served slices
JOBS = {
    # name: (the photo it starts from, the part of it that is sent, quality, prompt)
    "slice": ("room0", CLOSE, "high",
        "The first image is a close crop of a flash photograph of a restaurant table. The second "
        "image is another photograph from the same restaurant. It shows the house dish, a lasagna "
        "pizza, as a whole pie in a metal pan and as slices on plates. " + KEEP +
        "Change only the food on the plate in the first image. Replace it with one slice of that "
        "same lasagna pizza, served straight on the white plate, with no pan. It is a soft, saucy "
        "wedge of hot baked lasagna that slumps and melts the way real lasagna does on a plate: "
        "wide pasta sheets with ruffled edges sliding apart a little, a lot of deep red tomato "
        "sauce running out onto the plate around it, melted mozzarella stretching and dripping "
        "down its sides. Its top layer is a pizza top like the top of the pie in the second image: "
        "browned melted mozzarella and pepperoni slices. It has no raised bread crust: its edges "
        "are ruffled noodles and sauce, as in the second image, and it has the same deep red and "
        "orange-brown colours as the lasagna there. It sits in the same place on the plate, about "
        "as wide as the food it replaces, and its highest point stays below the far edge of the "
        "table, so that the whole slice is seen against the tablecloth and the plate. It is real "
        "food, messy, and it looks delicious. " + NOBODY),
    "gone": ("room0", WIDE, "medium",
        "This is part of a flash photograph of an empty restaurant at night. " + KEEP +
        "Change only one thing: the wooden chair at the nearest table, the one directly behind the "
        "plate whose slatted back rises just above the far edge of that table, has been taken away. "
        "Where it stood you now see what was behind it: the dark patterned carpet, and the lower "
        "part of the red and white checkered tablecloth of the table behind, which stays exactly "
        "where it is, the same size, with its own chair still tucked in. " + NOBODY),
    "chair": ("empty", WIDE, "medium",
        "This is part of a flash photograph of an empty restaurant at night. " + KEEP +
        "Nothing that is in the picture now moves or changes size. Add only one thing: one more "
        "wooden chair, belonging to the nearest table, the table with the plate. It has been pulled "
        "out for a guest: it stands on the carpet about a metre behind the far edge of that table, "
        "in the gap between that table and the table behind, a little to the left of the plate, and "
        "it is turned at an angle of about forty-five degrees so that the front of its seat is "
        "offered towards the camera. Its whole wooden seat and the tops of its front legs can be "
        "seen above the far edge of the table; the rest of its legs are hidden behind the table. It "
        "is the same kind of chair as the others, dark red-brown wood with a slatted back, lit by "
        "the same flash, a little larger than the chair of the table behind it, which it partly "
        "hides. The chair is empty. " + NOBODY),
}


def ask(job, i, images, outdir):
    quality, prompt = JOBS[job][2:]
    cmd = ["curl", "-s", "-m", "560", "https://api.openai.com/v1/images/edits", "-H", "@-",
           "-F", "model=gpt-image-2", "--form-string", "prompt=" + prompt,
           "-F", "size=1536x1024", "-F", "quality=" + quality, "-F", "output_format=png"]
    for image in images:
        cmd += ["-F", ("image[]=@" if len(images) > 1 else "image=@") + image]
    # The key goes in on standard input, so that it is never on a command line.
    out = subprocess.run(cmd, input="Authorization: Bearer " + os.environ["OPENAI_API_KEY"] + "\n",
                         capture_output=True, text=True).stdout
    try:
        data = json.loads(out)
        path = os.path.join(outdir, "%s-%d.png" % (job, i))
        with open(path, "wb") as f:
            f.write(base64.b64decode(data["data"][0]["b64_json"]))
        print(job, i, "ok", os.path.getsize(path), flush=True)
    except (ValueError, KeyError):
        print(job, i, "FAIL", out[:400], flush=True)


if __name__ == "__main__":
    photos, job, outdir = sys.argv[1:4]
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    start, (x0, y0, x1, y1) = JOBS[job][:2]
    made = build(photos)
    if start not in made:
        sys.exit("not there yet: " + start + ". The edits before this one have to be picked first.")
    with tempfile.TemporaryDirectory() as tmp:
        image = os.path.join(tmp, "in.png")
        part = np.clip(made[start] + 0.5, 0, 255).astype(np.uint8)[y0:y1, x0:x1]
        cv2.imwrite(image, cv2.resize(part, (1536, 1024), interpolation=cv2.INTER_LANCZOS4))
        images = [image]
        if job == "slice":      # what the dish looks like: the pie and the plates in the family snapshot
            like = os.path.join(tmp, "like.png")
            x0, y0, x1, y1 = DISH
            cv2.imwrite(like, cv2.imread(SNAPSHOT)[y0:y1, x0:x1])
            images.append(like)
        threads = [threading.Thread(target=ask, args=(job, i + 1, images, outdir)) for i in range(n)]
        [t.start() for t in threads]
        [t.join() for t in threads]
