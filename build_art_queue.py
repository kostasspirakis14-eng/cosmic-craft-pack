"""Builds art-queue.html: the Claude Design prompts that are still waiting, one card each with a Copy button.
python -I build_art_queue.py   (then publish art-queue.html as the "Cosmic Art Queue" artifact)

QUEUE lists the prompt files in the order to send them; take a file out when its art has arrived in src/.
The prompt is the text inside the ``` box of each claude-design-*.md.
"""
import html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

QUEUE = [  # (file, title, what comes back, how many images)
    ("claude-design-pets-ui.md", "Cosmic Craft: οθόνη Pets και ανταλλαγές",
     "Τα δύο φόντα (οθόνη Pets, παράθυρο ανταλλαγής), η μπάρα XP, το αστέρι, 5 κορνίζες πορτρέτου και 8 κουμπιά με animation.",
     "17 εικόνες"),
    ("../../minecraft-packs/cozy/claude-design-cozy-6a-ground.md", "Cozy pack 6a: έδαφος και πέτρα",
     "Χώμα, γρασίδι, μονοπάτι, άμμος, χιόνι, πάγος, πέτρα, cobblestone, deepslate, sandstone, οψιδιανός και magma.",
     "36 εικόνες"),
]


def prompt_of(name):
    blocks = re.findall(r"```\n(.*?)```", (HERE / name).read_text(encoding="utf-8"), re.S)
    assert len(blocks) == 1, f"{name}: expected one prompt box, found {len(blocks)}"
    return blocks[0].strip()


EMPTY = '\n  <p class="intro"><strong>Δεν περιμένει κανένα prompt.</strong> Όλα τα σχέδια είναι μέσα στο pack.</p>'
cards = []
for i, (name, title, what, count) in enumerate(QUEUE, 1):
    key = Path(name).name.removeprefix("claude-design-").removesuffix(".md")  # the cozy pack lives in its own folder
    cards.append(f"""
  <article class="card" data-key="{key}">
    <header>
      <span class="step">{i}</span>
      <div class="head">
        <h2>{html.escape(title)}</h2>
        <p class="what">{html.escape(what)}</p>
      </div>
      <span class="count">{html.escape(count)}</span>
    </header>
    <pre id="prompt-{key}" tabindex="0">{html.escape(prompt_of(name))}</pre>
    <div class="row">
      <button type="button" class="copy" id="copy-{key}" data-target="prompt-{key}">Αντιγραφή prompt</button>
      <button type="button" class="more" id="more-{key}" data-target="prompt-{key}" aria-expanded="false">Δείξε όλο το κείμενο</button>
      <label class="sent"><input type="checkbox" id="sent-{key}"> Το έστειλα</label>
    </div>
  </article>""")

page = (HERE / "art_queue_template.html").read_text(encoding="utf-8").replace("<!--CARDS-->", "".join(cards) or EMPTY).replace("<!--TOTAL-->", str(len(QUEUE)))
(HERE / "art-queue.html").write_text(page, encoding="utf-8")
print(f"art-queue.html: {len(QUEUE)} prompts, {len(page) // 1024} KB")
