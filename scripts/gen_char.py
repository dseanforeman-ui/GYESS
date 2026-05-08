"""Unified character generator — Sofia/Chris/Fabio/Nora through the same iso pipeline.
Usage: python gen_char.py <chris|sofia|fabio|nora> [more_ids...]
"""
import asyncio, base64, os, sys
from pathlib import Path
from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage
from PIL import Image

load_dotenv(Path(__file__).resolve().parent.parent / 'backend' / '.env')

# Shared style block (Sofia is the canon — never change this template)
STYLE = (
    "Isometric 3D character render in the EXACT same style as a Pixar-meets-GTA chibi "
    "character portrait. True 45-degree isometric viewing angle, NOT front-facing. "
    "Soft cel-shading with rounded volumes, no harsh outlines.\n\n"
    "{SUBJECT}\n\n"
    "Proportions: stylized 1:6 head-to-body chibi, slightly oversized head, soft features.\n\n"
    "Lighting: warm key light from upper-left (sunset orange/pink), cool cyan rim from "
    "upper-right, soft circular GROUND-SHADOW DISC directly under feet (semi-transparent "
    "dark teal). Vice City sunset palette throughout: hot pink, magenta, teal, warm orange. "
    "NO muddy greys, NO flat anime colors.\n\n"
    "Composition: full body head-to-toe centered with 8% padding, square 1:1 framing. "
    "BACKGROUND: SOLID PURE GREEN #00FF00 chroma-key fill behind the character. NO "
    "checkerboard, NO scenery, NO text, NO logo. Fill ALL pixels not part of the character "
    "(or his/her small ground shadow disc) with this exact pure green so it can be keyed "
    "out. The character must NOT contain any green pixels."
)

SUBJECTS = {
    'chris': (
        "Subject: muscular Black man, mid-20s, low fade haircut, full goatee, calm stoic "
        "expression, slight smirk. Shirtless showing defined chest and abs (warm umber skin "
        "with pink subsurface glow on highlights). Fitted jet-black sweatpants. Black low-top "
        "sneakers with white soles. Standing idle 3/4 view facing camera-right."
    ),
    'sofia': (
        "Subject: athletic Latina woman, mid-20s, long dark wavy hair pulled into a high "
        "ponytail, gold hoop earrings, confident smile. Tan-with-pink-undertone skin, "
        "subtle magenta lip gloss. Wearing a hot-pink crop sports-bra top and high-waist "
        "teal leggings, white-and-pink high-top sneakers. Toned arms, defined abs visible. "
        "Standing idle 3/4 view facing camera-right, one hand on hip."
    ),
    'fabio': (
        "Subject: tan Italian-American man, late-20s, slick wet-look black hair pushed back, "
        "stubble, charming half-smirk. Bronze skin with warm orange highlights. Shirtless "
        "showing cut beach-body abs and pec definition. Bright-white linen drawstring beach "
        "pants rolled at ankle, woven leather sandals. A thin gold chain necklace. Standing "
        "idle 3/4 view facing camera-right, weight on back leg."
    ),
    'nora': (
        "Subject: confident Black woman, mid-20s, long box braids with cyan accent strands, "
        "small gold septum ring, glossy magenta lipstick, calm playful smile. Rich brown "
        "skin with pink subsurface glow. Wearing a teal high-cut one-piece beach swimsuit "
        "with magenta side stripe, gold ankle chain, white sneakers. Athletic curves, toned "
        "shoulders. Standing idle 3/4 view facing camera-right, hand on hip."
    )
}

def chroma_key(p: Path):
    im = Image.open(p).convert('RGBA')
    px = im.load(); w, h = im.size; keyed = 0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            mx, mn = max(r, g, b), min(r, g, b)
            if g > 110 and g > r + 25 and g > b + 25:
                px[x, y] = (0, 0, 0, 0); keyed += 1
            elif r > 245 and g > 245 and b > 245:
                px[x, y] = (0, 0, 0, 0); keyed += 1
            elif r < 15 and g < 15 and b < 15:
                px[x, y] = (0, 0, 0, 0); keyed += 1
            elif mx > 230 and (mx - mn) < 22:
                px[x, y] = (0, 0, 0, 0); keyed += 1
            elif mx < 30 and (mx - mn) < 12:
                px[x, y] = (0, 0, 0, 0); keyed += 1
    im.save(p, 'PNG')
    print(f'   keyed {keyed} px ({(keyed/(w*h))*100:.1f}%)')

async def gen_one(cid):
    if cid not in SUBJECTS: print(f'unknown char {cid}'); return
    api_key = os.getenv('EMERGENT_LLM_KEY')
    chat = LlmChat(api_key=api_key, session_id=f'gyes-char-{cid}',
        system_message='You are a master isometric game-character artist.')
    chat.with_model('gemini', 'gemini-3.1-flash-image-preview').with_params(modalities=['image', 'text'])
    prompt = STYLE.replace('{SUBJECT}', SUBJECTS[cid])
    text, images = await chat.send_message_multimodal_response(UserMessage(text=prompt))
    if not images: print(f'ERR no image for {cid}'); return
    out = Path(f'/app/frontend/public/char-{cid}.png')
    out.write_bytes(base64.b64decode(images[0]['data']))
    print(f'Saved {out}')
    chroma_key(out)

async def main():
    only = sys.argv[1:] if len(sys.argv) > 1 else list(SUBJECTS.keys())
    for cid in only:
        try: await gen_one(cid)
        except Exception as e: print(f'ERR {cid}: {e}')

if __name__ == '__main__': asyncio.run(main())
