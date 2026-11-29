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
    ("claude-design-pets-1.md", "Pets 1: axolotl, τιγράκι, αλεπού, κόκκινο πάντα, capybara",
     "Τα πέντε pets που περπατάνε με τέσσερα πόδια: πρόσωπα που ανοιγοκλείνουν τα μάτια (και το πρόσωπο του ύπνου), "
     "γούνα, αυτιά, πόδια, ουρές, και το πορτοκάλι του capybara.", "5 pets · 38 εικόνες"),
    ("claude-design-pets-2.md", "Pets 2: πιγκουίνος, βάτραχος, T-Rex, γατάκι αστροναύτης",
     "Ο μικρός πιγκουίνος, ο βάτραχος με το μανιτάρι, το μωρό T-Rex και το γατάκι με τη γυάλινη φούσκα και τη στολή.",
     "4 pets · 33 εικόνες"),
    ("claude-design-pets-3.md", "Pets 3: φάλαινα, μέδουσα, αστεράκι, δράκος",
     "Τα τέσσερα pets που πετάνε: η φάλαινα του διαστήματος, η μέδουσα με τα αστέρια, το αστεράκι και το δρακάκι "
     "με τα φτερά.", "4 pets · 22 εικόνες"),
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
