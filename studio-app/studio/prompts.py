"""Generation prompts for the user's own media (ChatGPT Images, Google Flow). The app assembles them: the beat's narration + a fixed template per tool + the video's editable
'Look' text + 'no text in the image' + the aspect. Templates follow the Google / OpenAI guidance recorded in research/flow_facts_prompting.md and research/chatgpt_images_facts.md
(sections 3-5); the look descriptions per channel come later from skills/07-image-prompts.md. Pure functions: no Session, no files."""
import time

from . import packets

TOOLS = {"flow_image": "Google Flow: image (Nano Banana)", "chatgpt": "ChatGPT Images", "flow_video": "Google Flow: video clip"}
DEFAULT_TOOL = "flow_image"
ASPECTS = {"16:9": "wide landscape 16:9", "9:16": "tall vertical 9:16"}
LOOK_MAX = 600


def clean_look(s):
    """The 'Look' text of a video: one line, no control characters, capped. Empty by default (nothing is added to the prompts)."""
    return packets.safe_line(s or "", LOOK_MAX, pipes=False)


def build_prompt(tool, text, look="", aspect="16:9", seconds=None):
    """One prompt. text = the beat's narration (cleaned of control characters and fence words), look = the video's Look text, aspect '16:9' | '9:16', seconds = the beat's length (video only)."""
    if tool not in TOOLS:
        raise ValueError(f"unknown tool '{tool}'")
    nar = packets.safe_line(text, 2000, pipes=False)
    look = clean_look(look)
    shape = ASPECTS.get(aspect, ASPECTS["16:9"])
    q = f'"{nar}"' + ("" if nar[-1:] in ".!?" else ".")                     # the quoted narration, ending its own sentence
    if tool == "chatgpt":                                              # labelled sections: scene, subject, composition, look, constraints (OpenAI image-prompting guide)
        parts = [f"Scene: an image that shows what this narration describes: {q}",
                 "Subject and details: period-accurate materials, clothing and architecture; one clear subject.",
                 f"Composition: {shape}, wide shot, nothing important near the edges.",
                 f"Look: {look}." if look else "",
                 "Constraints: no text, captions, logos or watermark in the image; no modern objects."]
    elif tool == "flow_image":                                         # Nano Banana: subject, setting, composition, look; ask for historical accuracy; negatives as things to leave out
        parts = [f"{look}." if look else "",
                 f"A wide shot of the scene that this narration describes: {q}",
                 f"{shape}, clear composition.",
                 "Ensure historical accuracy for the period named. No text in the image.",
                 "Avoid: modern objects, text, logos, watermarks, extra limbs."]
    else:                                                              # Flow video (Omni / Veo): cinematography + subject + action + context + style; single shot; phrase exclusions as a scene WITHOUT things
        parts = ["Wide establishing shot with a slow camera move.",
                 f"The scene that this narration describes: {q}",
                 f"{look}." if look else "",
                 "Keep the motion subtle. In a single continuous shot, no scene cuts.",
                 "A scene with no modern buildings, vehicles, wires or text; no text in the image.",
                 f"{shape}." + (f" About {seconds:.0f} seconds." if seconds else "")]
    return " ".join(p for p in parts if p)


def prompts_packet(title, tool, beats, look="", aspect="16:9", now=None):
    """'Copy all prompts': every beat's prompt in one block. The narration inside the prompts is the user's own script text: fenced as DATA, one line per prompt (a line never starts with
    a fence marker), sanitised like the other packets. beats: split_beats() items (id, text, est_s)."""
    head = f'=== PROMPTS PACKET: {TOOLS[tool]} for "{packets.safe_line(title, 120)}" | {len(beats)} beats | made {now or time.strftime("%Y-%m-%d %H:%M")} ==='
    task = ("YOUR TASK\n"
            "Make one result per line below with the tool named in the header (copy the text after the beat number into it; it is already a complete prompt).\n"
            "Do not change the meaning of a prompt. Do not add text to the images. Save each result under the beat number and tell the user which file is which.")
    lines = [f"[beat {b.id}] {build_prompt(tool, b.text, look, aspect, b.est_s if tool == 'flow_video' else None)}" for b in beats]
    return "\n".join([head, task, packets.SCRIPT_BEGIN.replace("the narration, copied from the user's script", "narration inside prompts, copied from the user's script"), *lines, packets.SCRIPT_END, "=== END PROMPTS PACKET ==="])
