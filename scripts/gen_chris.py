"""Regenerate Chris with Sofia-matched art direction."""
import asyncio, base64, os, sys
from pathlib import Path
from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage
load_dotenv(Path(__file__).resolve().parent.parent / 'backend' / '.env')

PROMPT = (
    "Isometric 3D character render in the EXACT same style as a Pixar-meets-GTA chibi "
    "character portrait. True 45-degree isometric viewing angle, NOT front-facing. "
    "Soft cel-shading with rounded volumes, no harsh outlines.\n\n"
    "Subject: muscular Black man, mid-20s, low fade haircut, full goatee, calm stoic "
    "expression, slight smirk. Shirtless showing defined chest and abs (warm umber skin "
    "with pink subsurface glow on highlights). Fitted jet-black sweatpants. Black low-top "
    "sneakers with white soles. Standing idle 3/4 view facing camera-right.\n\n"
    "Proportions: stylized 1:6 head-to-body chibi, slightly oversized head, soft features.\n\n"
    "Lighting: warm key light from upper-left (sunset orange/pink), cool cyan rim from "
    "upper-right, soft circular GROUND-SHADOW DISC directly under feet (semi-transparent "
    "dark teal). Vice City sunset palette throughout: hot pink, magenta, teal, warm orange. "
    "NO muddy greys, NO flat anime colors.\n\n"
    "Composition: full body head-to-toe centered with 8% padding, square 1:1 framing. "
    "BACKGROUND: SOLID PURE GREEN #00FF00 chroma-key fill behind the character. NO "
    "checkerboard, NO scenery, NO text, NO logo. Fill ALL pixels not part of the character "
    "(or his small ground shadow disc) with this exact pure green so it can be keyed out. "
    "The character himself must NOT contain any green pixels."
)
async def main():
    api_key = os.getenv('EMERGENT_LLM_KEY')
    if not api_key: print('ERR: no key'); sys.exit(1)
    chat = LlmChat(api_key=api_key, session_id='gyes-chris-v2',
        system_message='You are a master isometric game-character artist.')
    chat.with_model('gemini', 'gemini-3.1-flash-image-preview').with_params(modalities=['image', 'text'])
    text, images = await chat.send_message_multimodal_response(UserMessage(text=PROMPT))
    if not images: print('ERR: no images'); sys.exit(2)
    out = Path('/app/frontend/public/char-chris.png')
    out.write_bytes(base64.b64decode(images[0]['data']))
    print(f'Saved {out}')
if __name__ == '__main__':
    asyncio.run(main())
    # Post-process: chroma-key out pure green chroma background server-side
    try:
        from PIL import Image
        p = Path('/app/frontend/public/char-chris.png')
        im = Image.open(p).convert('RGBA')
        px = im.load()
        w, h = im.size
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                # green dominant → transparent
                if g > 110 and g > r + 25 and g > b + 25:
                    px[x, y] = (0, 0, 0, 0)
                # near-white halo
                elif r > 240 and g > 240 and b > 240:
                    px[x, y] = (0, 0, 0, 0)
        im.save(p, 'PNG')
        print(f'Chroma-keyed and saved {p}')
    except Exception as e:
        print(f'Post-process failed: {e}')
