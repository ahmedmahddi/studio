"""One-off author tool: writes the first draft of projects/why-we-forget (script, sources, image manifest).

Kept in the repo so the draft is reproducible and reviewable. Narration, claims and shots are
edited here, then re-run; the owner approves the resulting script.json / sources.json.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "projects" / "why-we-forget"
REF = ROOT / "projects" / "why-life-feels-shorter"


def dump(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def bg(c1: str, c2: str) -> dict:
    return {"type": "color", "color": c1, "color2": c2, "motion": "static"}


INK, SLATE, EMBER = "#0e1116", "#1f2a36", "#2a1d18"

# --------------------------------------------------------------------------- script --
SCENES = [
    ("s01", [], "Think back to last Tuesday. Not the big moments, the ordinary ones. What did you have for lunch? "
     "Who was the first person you spoke to? If those details are already gone, you're in good company. "
     "In 1879, one man set out to measure exactly how fast memories slip away. What he found started a hunt "
     "that has lasted more than a hundred and forty years: the search for why we forget.",
     "COLD OPEN. The adult in the yellow scarf at an ordinary table; amber memory-lights drift out of an "
     "open window. Title lands on the dissolve into the corridor of identical days.",
     bg(INK, SLATE), [{"type": "text", "text": "Why We Forget", "style": "title", "start": 22.0}]),

    ("s02", ["c1_method"], "His name was Hermann Ebbinghaus, and his plan was unusual. Instead of studying memory "
     "through stories or experiences, he built lists of meaningless syllables, so that nothing he already "
     "knew could help him. Then, through 1879 and 1880, he became his own experiment. He learned series of "
     "thirteen syllables until he could recite each one twice without a mistake. Later, he learned the same "
     "series again. And he measured one thing: how much time the second learning saved him. If any time was "
     "saved, something of the first learning was still there.",
     "Archival portrait, then the lamplit study (illustration, researcher seen from behind). Blank cards, "
     "pocket watch. Source caption: Ebbinghaus (1885).",
     bg(EMBER, INK), [{"type": "text", "text": "Ebbinghaus (1885), Über das Gedächtnis", "style": "source", "start": 2.0}]),

    ("s03", ["c2_curve"], "The result became the most famous graph in memory research. One hour after learning, "
     "he needed about half of the original effort to learn a series again. After a day, only about a third "
     "of the work was still saved. But then the fall slowed down. After six days, about a quarter remained. "
     "And even after a whole month, about a fifth of the original learning was still paying off. Forgetting "
     "is fast at first, and then slow.",
     "THE CURVE. Honest line chart from Ebbinghaus's own table: relearning time saved (%), seven intervals. "
     "Points light up on the spoken intervals. Label: one subject; savings, not recall.",
     {"type": "chart", "color": INK, "color2": SLATE, "start": 0.3,
      "box": {"x": 0.1, "y": 0.06, "w": 0.8, "h": 0.6},
      "chart": {"kind": "line", "title": "Ebbinghaus (1885): relearning time saved (%)",
                "labels": ["20 min", "1 h", "8.8 h", "1 day", "2 days", "6 days", "31 days"],
                "values": [58.2, 44.2, 35.8, 33.7, 27.8, 25.4, 21.1], "min": 0, "max": 70, "duration": 6.0}},
     [{"type": "text", "text": "One subject: Ebbinghaus himself. Measured as time saved, not words recalled.",
       "style": "caption", "position": {"x": 0.5, "y": 0.73}, "start": 4.0}]),

    ("s04", ["c6b_ebbinghaus_sleep_hint"], "But one part of the curve looked wrong to him. Between about nine "
     "hours and a full day, he had barely forgotten anything more. Ebbinghaus suspected an error. Even if "
     "night and sleep slowed forgetting, he wrote, the figure still didn't seem credible. So he set the "
     "puzzle aside.",
     "The study at night: moonlit window, the sleeping town. The curve's flat stretch between 8.8 h and "
     "1 day glows on a ghosted chart.",
     bg(INK, "#1b2230"), []),

    ("s05", ["c6_sleep", "c6b_ebbinghaus_sleep_hint"], "Almost forty years later, two researchers at Cornell, "
     "Jenkins and Dallenbach, picked that puzzle up. Their study was tiny, with just two main volunteers. "
     "The volunteers learned nonsense syllables, and then either went to sleep, or carried on with their "
     "day. After eight hours of sleep, one of them recalled eight syllables. After eight hours awake, only "
     "three. Awake, recall kept falling. After sleep, it levelled off. Their conclusion changed the "
     "question. Forgetting, they wrote, is not so much the decay of old memories as the interference of "
     "the new with the old. And Ebbinghaus's strange figures? Not only credible, they said. Confirmed.",
     "Night dormitory (sleep) against a busy daytime street (interference): slate shapes jostle amber "
     "lights. Two-bar graphic, same subject, same unit: 8 vs 3 syllables. Source caption.",
     bg(INK, SLATE), [{"type": "text", "text": "Jenkins & Dallenbach (1924), American Journal of Psychology",
                       "style": "source", "start": 2.0}]),

    ("s06", ["c3_replication"], "In 2015, two researchers repeated Ebbinghaus's experiment as closely as they "
     "could. Again there was a single subject: one of the authors, who spent seventy hours learning and "
     "relearning lists. His forgetting curve looked remarkably like the original. And it was not "
     "completely smooth. Starting at the twenty-four hour mark, there was a small jump upward. More than a "
     "century later, Ebbinghaus's bump was still there.",
     "Match cut: the 1880 desk becomes a modern desk in the same composition, empty chair. The 2015 points "
     "draw over the 1885 curve. Source caption: Murre & Dros (2015), PLOS ONE.",
     bg(SLATE, INK), [{"type": "text", "text": "Murre & Dros (2015), PLOS ONE", "style": "source", "start": 1.5}]),

    ("s07", ["c4_spacing_ebbinghaus", "c5_spacing_meta"], "Ebbinghaus had spotted something else as well. "
     "To relearn a series, thirty-eight repetitions spread over three days did as much good as sixty-eight "
     "crammed into the day before. He called the conclusion only probable. More than a century later, a "
     "review of three hundred and seventeen experiments tested the idea at scale. Spreading study out "
     "beats massing it together. And the longer you need to remember something, the longer the best gap "
     "between study sessions becomes.",
     "Lanterns spaced along a hillside path at dusk versus one bonfire burning out. 38 vs 68 repetitions "
     "(same unit). Counter: 317 experiments. Source caption: Cepeda et al. (2006).",
     bg(EMBER, INK), [{"type": "text", "text": "Cepeda et al. (2006), Psychological Bulletin",
                       "style": "source", "start": 14.0}]),

    ("s08", ["c7_bartlett", "c7b_war_of_ghosts_modern"], "But lists of syllables leave out what memory is "
     "mostly for: meaning. In 1932, the psychologist Frederic Bartlett argued that remembering is not the "
     "replay of fixed traces. It is an act of reconstruction. Each time we remember, we rebuild. One of the "
     "stories Bartlett used, a folktale called The War of the Ghosts, is still used in memory research "
     "today, to study how a story both holds together and changes with sleep and recall.",
     "A house rebuilt from floating fragments of paper and light; an old book whose pages lift away as "
     "light and change shape. No direct quotation on screen (wording unverified).",
     bg(INK, EMBER), []),

    ("s09", ["c8_loftus"], "And if memory is rebuilt, can someone else steer the rebuilding? In 1974, Loftus "
     "and Palmer showed people a film of a car crash, then asked how fast the cars were going when they hit "
     "each other. For some people, one word was different. Not hit, but smashed. That group estimated "
     "higher speeds. And a week later, they were more likely to say they had seen broken glass. There was "
     "no broken glass in the film.",
     "A 1970s screening room, audience from behind, the screen a blank amber glow (no crash shown). Then "
     "glass shards that dissolve: the glass that was never there. No numbers on screen.",
     bg(INK, SLATE), [{"type": "text", "text": "Loftus & Palmer (1974), J. Verbal Learning and Verbal Behavior",
                       "style": "source", "start": 2.5}]),

    ("s10", ["c9_testing"], "So how do we hold on to what matters? In 2006, Roediger and Karpicke had students "
     "either study material again, or test themselves on it. Five minutes later, studying again looked "
     "like the winner. But two days later, and again after a week, the students who had tested themselves "
     "remembered much more. Studying again felt better. It made students more confident. Testing "
     "actually worked.",
     "The adult at a lamplit desk with face-down cards, amber lights rising as each is recalled. Timeline "
     "graphic: 5 min / 2 days / 1 week, which method wins at each (no invented numbers).",
     bg(EMBER, INK), [{"type": "text", "text": "Roediger & Karpicke (2006), Psychological Science",
                       "style": "source", "start": 2.0}]),

    ("s11", ["c10_adaptive"], "Which brings us back to forgetting. Some researchers now argue that it isn't "
     "simply failure. In their view, letting details fade clears away what is out of date, and helps us "
     "generalise instead of clinging to one moment from the past. The goal of memory, they suggest, is not "
     "to keep everything. It is to help us decide what to do next. Ebbinghaus measured how fast we forget. "
     "A century and a half later, the better question may be: what is forgetting for?",
     "The adult pruning an orchard at golden hour, leaves falling as amber light. Closing: hilltop at dawn, "
     "town lights going out and new ones lighting. Caption: 'an argument, not a settled fact'.",
     bg(EMBER, SLATE), [{"type": "text", "text": "Richards & Frankland (2017), Neuron: an argument, not a settled fact",
                         "style": "source", "start": 2.0}]),
]

script = json.loads((P / "script.json").read_text())
script.update({
    "series": "mind-and-time",
    "voice": {"provider": "deepgram", "voice": "aura-2-pluto-en", "preview_provider": "flite",
              "preview_voice": "slt", "tempo": 1.0},
    "music": {"file": "assets/music/pad.wav", "volume": 0.3},
    "transition": {"type": "fade", "duration": 0.6},
    "subtitles": {"burn": True},
    "scenes": [{"id": sid, "claims": claims, "narration": text, "direction": direction,
                "background": background, "layers": layers}
               for sid, claims, text, direction, background, layers in SCENES],
})
dump(P / "script.json", script)

# -------------------------------------------------------------------------- sources --
research = json.loads((P / "research" / "research.json").read_text())
stamp = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
claims = []
for c in research["claims"]:
    c = dict(c)
    c["verified_by"] = ("research subagent (Claude) matched each quote against the opened page; orchestrator "
                        "re-fetched and spot-checked Ebbinghaus Ch. VII-VIII, Murre & Dros 2015 and Cepeda 2006")
    c["verified_at"] = stamp
    if c.get("note"):
        c["caveat"] = c.pop("note")
    claims.append(c)
dump(P / "sources.json", {"sources": research["sources"], "claims": claims,
                          "data": {"ebbinghaus_savings": research["ebbinghaus_data"]}})

# ------------------------------------------------------------------- image manifest --
ref = json.loads((REF / "image_manifest.json").read_text())
ident = json.loads(json.dumps(ref["identity"]))
ident["name"] = "Lantern of Memory: Why We Forget"
ident["logline"] = ("Memories are warm lantern-lights; forgetting is the slate fog that gathers around them. "
                    "Some lights fade, some are knocked out by new ones, and some are rebuilt a little "
                    "differently each time they are lit.")
ident["characters"] = {
    "adult": ref["identity"]["characters"]["adult"],
    "researcher": ("THE RESEARCHER: a bearded man of about thirty in an 1880s dark frock coat and waistcoat, seen "
                   "ONLY from behind or as a small silhouette at a desk; never a face. He is a dramatised "
                   "stand-in, not a portrait of anyone."),
}
ident["motifs"] = [
    "Amber lantern-lights = memories. They dim and drift away when forgotten, flicker when disturbed by "
    "slate-grey shapes (interference), and re-light slightly changed when recalled (reconstruction).",
    "The adult's mustard-yellow scarf is the channel's recurring thread: the viewer's stand-in in the present.",
    "The same desk composition is used in 1880 and in the present day, so the two match-cut.",
    "The film opens on an ordinary evening and closes on a dawn hilltop (bookend: forgetting, then renewal).",
]
ident["rules"] = ref["identity"]["rules"] + [
    "No depiction of any real historical person's face; THE RESEARCHER is a generic period figure seen from behind.",
]


def shot(code, file, scene, sentence, purpose, scene_prompt, composition, camera_angle, lighting, layers,
         camera_move, t_in, t_out, text_space=None, role="plate", transparent=False, required=True,
         offset=0.0, parallax=None, fallback=None):
    s = {"code": code, "file": file, "scene": scene, "cue": {"sentence": sentence, "offset": offset},
         "role": role, "transparent": transparent, "aspect": "3:2 landscape", "size": "1536x1024",
         "required": required, "purpose": purpose, "scene_prompt": scene_prompt, "composition": composition,
         "camera_angle": camera_angle, "lighting": lighting,
         "layers": dict(zip(("foreground", "midground", "background"), layers)),
         "camera_move": camera_move, "transition": {"in": t_in, "out": t_out}}
    if text_space:
        s["text_space"] = text_space
    if parallax:
        s["parallax"] = parallax
    if fallback:
        s["fallback"] = fallback
    return s


SHOTS = [
    shot("WF-01", "wf01_ordinary_evening.png", "s01", 0, "Hook: an ordinary day already slipping away.",
         "THE ADULT sits alone at a small kitchen table by a tall window at dusk, seen in three-quarter rear view, "
         "a half-finished cup of tea and a plate beside them. The room is in cool routine slate tones. Through the "
         "open window, a dozen tiny amber lantern-lights drift up and away into the blue evening, fading as they go.",
         "Medium-wide. The adult sits right of centre, the window fills the left half. The drifting lights trail "
         "from the window towards the upper left.", "Seated eye level, 35 mm feel.",
         "Cool blue dusk from the window, one small warm lamp on the table; the scarf is the only strong yellow.",
         ("table edge, cup", "the adult at the table", "window, evening sky, drifting lights"),
         "Slow push-in towards the window (1.00 to 1.08) as the lights drift away.", "fade from black",
         "film dissolve to WF-02"),
    shot("WF-02", "wf02_corridor_of_days.png", "s01", 4, "Title card: identical days dissolving into fog.",
         "An endless corridor of identical grey doors receding into slate fog, each doorway faintly lit; near the "
         "camera a few doors glow warm amber, the rest fade to grey in the distance. Loose blank paper pages float "
         "down the corridor.", "Symmetrical one-point perspective, vanishing point at centre.",
         "Eye level, 28 mm feel.", "Cool diffuse fog light; warm amber spill from the nearest doors.",
         ("floating blank pages", "near amber doorways", "grey doors receding into fog"),
         "Slow forward dolly down the corridor (scale 1.00 to 1.12).", "film dissolve from WF-01",
         "dissolve to the archival portrait (s02)",
         text_space="The centre third (around the vanishing point) holds the title 'Why We Forget'."),
    shot("WF-03", "wf03_study_1879.png", "s02", 1, "The self-experiment: lamplit study, 1879.",
         "A modest 1879 scholar's study at night. THE RESEARCHER sits at a wooden desk, seen from directly behind, "
         "bent over rows of small blank paper cards laid out in neat lines. An oil lamp, an open pocket watch, an "
         "inkwell and a closed notebook. Bookshelves fade into darkness.",
         "The desk and figure sit in the right half; the cards spread across the lower centre. Left third is dark "
         "shelving.", "Slightly above, over-the-shoulder from behind, 35 mm feel.",
         "A single warm oil lamp, deep ember shadows, dust in the lamplight.",
         ("desk edge with cards", "the researcher", "shelves in darkness"),
         "Slow lateral truck right (3% of width) towards the lamp.", "dissolve from portrait",
         "cut to WF-04 (insert)",
         text_space="Upper-left dark shelving can hold a source caption."),
    shot("WF-04", "wf04_cards_and_watch.png", "s02", 3, "Insert: learning, timed.",
         "Close-up of a man's hands in 1880s cuffs turning over one small blank card among neat rows of blank cards "
         "on a wooden desk. An open brass pocket watch beside them, its hands visible but no numerals readable. "
         "The cards are completely blank.", "Tight insert; the watch in the left third, hands and cards centre-right.",
         "Top-down at a 60-degree angle, macro 85 mm feel, shallow depth of field.",
         "Warm lamplight from the upper right, rich ember shadows.",
         ("cards in focus", "hands", "desk grain falling out of focus"),
         "Very slow push-in on the watch (1.00 to 1.06).", "cut from WF-03", "zoom-through into the chart (s03)"),
    shot("WF-05", "wf05_descending_stair.png", "s03", 4, "The curve as a landscape: steep, then gentle.",
         "A vast staircase carved into a misty cliff, descending from upper left to lower right: the first steps are "
         "very steep and tall, then they become long, almost flat terraces that stretch away into fog. Small amber "
         "lanterns sit on each step, bright at the top and growing dimmer further down, but never quite going out.",
         "The steep section occupies the left third, the long flat terraces sweep across the right two-thirds.",
         "Side-on, slightly elevated, 50 mm feel.", "Late-afternoon light from the left, slate fog to the right.",
         ("nearest terraces", "the staircase", "cliff and fog"),
         "Slow pan left to right following the steps downwards.", "dissolve from the chart",
         "dissolve to WF-06"),
    shot("WF-06", "wf06_study_at_night.png", "s04", 0, "The puzzle at night: did sleep slow forgetting?",
         "The same 1879 study late at night, now empty: the lamp turned low, the cards stacked. Through the window, "
         "a moonlit small German town asleep, its roofs silver, only one or two windows still glowing amber.",
         "The window fills the centre; the desk silhouette is in the lower right foreground.",
         "Eye level from inside the room, 35 mm feel.", "Cool moonlight, a very low warm lamp glow.",
         ("desk silhouette", "window frame", "sleeping town under moonlight"),
         "Slow push towards the window (1.00 to 1.07).", "dissolve from WF-05", "fade through black to WF-07"),
    shot("WF-07", "wf07_dormitory_sleep.png", "s05", 2, "Sleep: memories held steady.",
         "A 1920s university dormitory room at night, two narrow iron beds with sleeping figures seen only as shapes "
         "under blankets, far from camera. Above the beds, a few amber lantern-lights hover calmly, perfectly still.",
         "Wide; the beds sit in the lower half, the still lights in the upper centre.",
         "Eye level from the doorway, 28 mm feel.", "Moonlight through tall windows, very still, deep blue.",
         ("door frame edge", "beds and sleepers", "tall windows"),
         "Almost static; a 1% drift to stress stillness.", "fade up from black",
         "hard cut to WF-08 (contrast)"),
    shot("WF-08", "wf08_busy_street_interference.png", "s05", 4, "Waking: new experience interferes.",
         "A bustling 1920s American college-town street at midday, crowds of small, unidentifiable figures, a tram, "
         "flapping blank newspapers. Among them, a handful of amber lantern-lights are being jostled and dimmed by "
         "swirling slate-grey shapes.", "Wide, busy; the amber lights cluster in the centre being pushed apart.",
         "Slightly elevated, 35 mm feel.", "Flat, bright overcast daylight in slate tones; the amber lights are the only warmth.",
         ("blowing blank papers", "crowds and tram", "storefronts"),
         "Quick handheld-feel drift (2% shake) then settle.", "hard cut from WF-07", "dissolve to WF-09"),
    shot("WF-09", "wf09_desk_present_day.png", "s06", 0, "135 years later, the same desk.",
         "A present-day small study at night in exactly the same composition as the 1879 study: a plain wooden desk "
         "with a closed laptop, a phone face-down, a desk lamp, neat stacks of blank index cards, and an empty "
         "office chair pushed back. The scene is empty of people.",
         "Desk in the right half, cards across the lower centre, dark shelving in the left third (matching WF-03).",
         "Slightly above, from behind the chair, 35 mm feel (match WF-03).",
         "A single warm desk lamp, cool blue monitor-free shadows.",
         ("desk edge with cards", "chair and desk", "shelves"),
         "Slow lateral truck right, the same speed as WF-03 for the match cut.", "match cut from WF-03 composition",
         "dissolve to WF-10"),
    shot("WF-10", "wf10_lanterns_spaced_path.png", "s07", 2, "Spacing: many small lights over time.",
         "At dusk, a winding hillside path dotted with small amber lanterns spaced at even intervals over three "
         "low hills, all still glowing. In the foreground, THE ADULT walks the path, seen from behind. In the far "
         "valley to the right, a single large bonfire is burning out to grey smoke.",
         "The path winds from lower left to the upper right; the dying bonfire is small, far right.",
         "Slightly elevated, behind the adult, 35 mm feel.", "Fading golden dusk light, cool slate valley.",
         ("the adult on the path", "lanterns over the hills", "valley with dying bonfire"),
         "Slow crane up and forward over the path (1.00 to 1.10).", "dissolve from WF-09", "dissolve to WF-11",
         text_space="Upper-left sky can hold a counter and source caption."),
    shot("WF-11", "wf11_rebuilt_house.png", "s08", 1, "Reconstruction: memory is rebuilt, not replayed.",
         "A small house being rebuilt in mid-air out of floating fragments: blank paper scraps, pieces of glowing "
         "amber light, and slate-grey fog. Some parts are solid, some are still drifting into place, and some "
         "pieces fit slightly differently from the gaps. THE ADULT stands at the bottom of the frame, seen from "
         "behind, looking up at it.", "The house floats centre; the adult is small in the lower centre.",
         "Low angle looking up, 28 mm feel.", "Soft warm light from within the house, cool fog around.",
         ("the adult", "the floating house", "foggy evening sky"),
         "Slow push-in towards the house (1.00 to 1.08) with fragments drifting.", "dissolve from WF-10",
         "dissolve to WF-12"),
    shot("WF-12", "wf12_book_of_light.png", "s08", 3, "A story that changes as it is retold.",
         "An old open book on a dark wooden table. Its blank pages lift off one by one and drift upwards, turning "
         "into small paper birds made of amber light; as they rise, each bird changes shape slightly from the "
         "last. The pages carry no writing.", "The book in the lower third, the rising birds fill the upper two-thirds.",
         "Eye level with the table, 50 mm feel.", "Warm glow from the pages themselves, night-ink background.",
         ("book", "rising light-birds", "darkness"), "Slow tilt up following the birds.", "dissolve from WF-11",
         "fade through black to WF-13"),
    shot("WF-13", "wf13_screening_room_1974.png", "s09", 1, "The film: a crash shown, a question asked.",
         "A small 1970s university classroom darkened for a film: rows of seated people seen only from behind as "
         "silhouettes, a projector beam cutting through dusty air, the screen at the front glowing a soft blank "
         "amber with no image on it.", "The screen in the upper centre, the projector beam from the upper right.",
         "From the back row, eye level, 35 mm feel.", "Only the projector light; deep slate shadows.",
         ("backs of heads", "rows of seats", "the glowing blank screen"),
         "Slow push towards the screen (1.00 to 1.06).", "fade up from black", "cut to WF-14"),
    shot("WF-14", "wf14_glass_never_there.png", "s09", 4, "False memory: glass that was never there.",
         "Shards of broken glass hang suspended in the air over an empty, rain-wet night street, catching amber "
         "streetlight; at the edges of the frame the shards are dissolving into slate mist, as if they were never "
         "real. No cars, no people.", "Shards concentrated in the centre, dissolving towards the edges.",
         "Low angle, 35 mm feel, shallow depth of field.", "Amber streetlight from the left, blue night elsewhere.",
         ("nearest shards in focus", "more shards", "empty wet street"),
         "Very slow drift right with shards at different depths (2.5D).", "cut from WF-13", "dissolve to WF-15"),
    shot("WF-15", "wf15_testing_cards.png", "s10", 1, "Retrieval practice: testing yourself.",
         "THE ADULT at a lamplit desk at night, seen in three-quarter rear view, turning over one of a stack of "
         "blank index cards; as each card is turned, a small amber lantern-light rises from it and stays glowing "
         "above the desk. Several such lights already hover there.",
         "The adult left of centre, the rising lights in the upper right.",
         "Over-the-shoulder, 35 mm feel (echoes WF-03 and WF-09).", "Warm desk lamp, cool blue room.",
         ("card stack", "the adult", "dark room with hovering lights"),
         "Slow push-in (1.00 to 1.07).", "dissolve from WF-14", "dissolve to WF-16"),
    shot("WF-16", "wf16_orchard_pruning.png", "s11", 1, "Forgetting as pruning: clearing the outdated.",
         "THE ADULT in an orchard at golden hour, seen from behind, pruning a fruit tree; cut twigs and leaves fall "
         "and turn into fading amber sparks before they reach the ground, while the tree's remaining branches "
         "glow healthy and strong.", "The adult and tree centre-left, falling sparks centre, open orchard to the right.",
         "Eye level, 50 mm feel.", "Low warm golden-hour sun from the right, long shadows.",
         ("falling leaves and sparks", "the adult and the tree", "orchard rows"),
         "Slow lateral truck left.", "dissolve from WF-15", "dissolve to WF-17"),
    shot("WF-17", "wf17_dawn_hilltop.png", "s11", 4, "Closing: renewal at dawn.",
         "THE ADULT stands on a hilltop at dawn, seen from behind, looking over a valley town. In the town some "
         "amber window-lights are going out while new ones are flickering on. The sky shifts from slate blue to "
         "warm parchment at the horizon.", "The adult stands right of centre on the hill, the town spreads below left.",
         "Behind and slightly below the adult, 35 mm feel.", "Dawn light rising behind the far hills.",
         ("grass on the hilltop", "the adult", "valley town and dawn sky"),
         "Slow pull back (1.10 to 1.00) and fade out.", "dissolve from WF-16", "fade to black (end)",
         text_space="The sky above the horizon can hold the closing line."),
    shot("WF-T1", "wft1_thumbnail_watch.png", "thumb", 0, "Thumbnail A: a memory dissolving.",
         "A single antique brass pocket watch floating against a deep slate background, its lower half crumbling "
         "into hundreds of glowing amber particles that drift away. No numerals readable on the dial.",
         "The watch in the right half; the left half is empty dark background for a large title.",
         "Straight on, 85 mm feel.", "Dramatic warm rim light, deep shadows.",
         ("particles", "the watch", "dark slate background"), "n/a (still)", "n/a", "n/a",
         text_space="The whole left half stays empty for the thumbnail title.", role="thumbnail", required=False),
]

manifest = {
    "manifest_version": 1,
    "project": "why-we-forget",
    "title": script["title"],
    "generator": ref["generator"],
    "delivery": ref["delivery"],
    "identity": ident,
    "shots": SHOTS,
    "archival": [
        {"scene": "s02", "commons": "File:Ebbinghaus2.jpg", "licence": "PD-old-70",
         "why": "Hermann Ebbinghaus is a real historical person: an authentic portrait, not an illustration."},
        {"scene": "s02", "commons": "File:Memory_1913_pg_42.png", "licence": "PD-US",
         "why": "A page graphic from the 1913 English translation, as period texture."},
    ],
    "procedural": [
        {"scene": "s03", "what": "Forgetting-curve line chart from Ebbinghaus's own table (relearning time saved, %)."},
        {"scene": "s05", "what": "Two bars, same subject and unit: 8 syllables after sleep vs 3 after waking (Jenkins & Dallenbach 1924)."},
        {"scene": "s06", "what": "The 2015 replication curve drawn over the 1885 curve (shape only; no invented values)."},
        {"scene": "s07", "what": "38 vs 68 repetitions (same unit), then a counter: 317 experiments (Cepeda et al. 2006)."},
        {"scene": "s10", "what": "Three-step timeline (5 min, 2 days, 1 week): which method wins at each; no numbers."},
    ],
}
dump(P / "image_manifest.json", manifest)
print("wrote script.json, sources.json, image_manifest.json", file=sys.stderr)
