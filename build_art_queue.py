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
    ("claude-design-hats-2.md", "Καπέλα",
     "Κουκούλα axolotl και τίγρη, αυτάκια γάτας, ακουστικά, αυτιά λαγού, φράουλα, μανιτάρι, στεφάνι λουλουδιών, "
     "φωτοστέφανο, κερατάκια, σκουφάκι με έλικα και συννεφάκι.", "12 καπέλα · 34 εικόνες"),
    ("claude-design-back-balloons.md", "Φτερά, jetpack και μπαλόνια",
     "Φτερά αγγέλου, νυχτερίδας και πεταλούδας, το jetpack, το σακίδιο axolotl και τα δύο μπαλόνια.", "7 cosmetics · 15 εικόνες"),
    ("claude-design-effects.md", "Εφέ, αυγό και δώρο",
     "Πατουσάκι, φαντασματάκι, αστέρι που πέφτει, το Cosmic Egg σε 3 στάδια, κουτί δώρου, τάφος-γατούλα, φιόγκος, "
     "μετάλλιο και η σκιά για όσα είναι κλειδωμένα.", "16 εικόνες"),
    ("claude-design-icons.md", "Εικονίδια του μενού",
     "Οι καρτέλες και τα κουμπιά της Wardrobe, και τα εικονίδια για trails, τάφους, εφέ και χρώματα ονόματος.", "42 εικονίδια"),
]


def prompt_of(name):
    blocks = re.findall(r"```\n(.*?)```", (HERE / name).read_text(encoding="utf-8"), re.S)
    assert len(blocks) == 1, f"{name}: expected one prompt box, found {len(blocks)}"
    return blocks[0].strip()


cards = []
for i, (name, title, what, count) in enumerate(QUEUE, 1):
    key = name.removeprefix("claude-design-").removesuffix(".md")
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

page = (HERE / "art_queue_template.html").read_text(encoding="utf-8").replace("<!--CARDS-->", "".join(cards)).replace("<!--TOTAL-->", str(len(QUEUE)))
(HERE / "art-queue.html").write_text(page, encoding="utf-8")
print(f"art-queue.html: {len(QUEUE)} prompts, {len(page) // 1024} KB")
