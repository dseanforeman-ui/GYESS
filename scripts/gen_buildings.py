"""Generate isometric V1 building art via Gemini Nano Banana, then chroma-key."""
import asyncio, base64, os, sys
from pathlib import Path
from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage
from PIL import Image

load_dotenv(Path(__file__).resolve().parent.parent / 'backend' / '.env')

BUILDINGS = {
    'gym': (
        "ISOMETRIC 3D building render, true 45-degree top-down 3/4 view, soft cel-shaded, "
        "Pixar-meets-GTA Vice City art style. Slightly chibi proportions.\n\n"
        "Subject: small ART DECO 1980s Miami GYM, 2 stories tall, square footprint about 3 "
        "tiles wide. Pink/magenta + purple stucco walls with classic art-deco horizontal "
        "stripe banding in cyan. Curved corners. Big curved-glass ground-floor entrance with "
        "open glass double doors letting you see ONE TREADMILL inside. On the roof, a HUGE "
        "horizontal NEON SIGN that reads 'GYM' in bright pink neon tubes (clearly readable). "
        "A few small portholes / round windows on the upper floor. Pastel sunset highlights "
        "on the upper-left wall, soft cool teal shadow on lower-right.\n\n"
        "BACKGROUND: SOLID PURE GREEN #00FF00 chroma fill behind the building, NO ground, NO "
        "scenery, NO sky, NO checkerboard. Building centered with 8% padding, 1:1 framing.\n\n"
        "Vice City sunset palette: hot pink, magenta, teal, warm orange. NO muddy greys."
    ),
    'juice': (
        "ISOMETRIC 3D building render, true 45-degree top-down 3/4 view, soft cel-shaded, "
        "Pixar-meets-GTA Vice City art style. Slightly chibi proportions.\n\n"
        "Subject: small open-front JUICE BAR KIOSK, 1 story, square footprint about 2 tiles "
        "wide. Teal/cyan walls, open front counter with PINK + WHITE STRIPED AWNING above "
        "the counter window. On the counter: a chrome BLENDER (cyan jar, silver base) and "
        "a small pile of FRESH FRUIT (orange, lime, strawberry). Tiny chalkboard menu sign. "
        "Wood-paneled counter. A round neon 'JUICE' sign on the side wall in cyan neon. "
        "Warm sunset highlight on the upper-left wall, soft pink rim light on right.\n\n"
        "BACKGROUND: SOLID PURE GREEN #00FF00 chroma fill behind the building, NO ground, NO "
        "scenery, NO sky, NO checkerboard. Building centered with 8% padding, 1:1 framing.\n\n"
        "Vice City sunset palette: hot pink, magenta, teal, warm orange. NO muddy greys."
    ),
    'hotel': (
        "ISOMETRIC 3D building render, true 45-degree top-down 3/4 view, soft cel-shaded, "
        "Pixar-meets-GTA Vice City art style. Slightly chibi proportions.\n\n"
        "Subject: 'THE DUKE' boutique ART DECO HOTEL, 4 stories tall, square footprint about "
        "3 tiles wide. Cream + soft peach stucco walls with vibrant magenta and teal art-deco "
        "vertical stripe banding. Curved corner facade. Rows of small balconies with pink "
        "neon railings on every floor. A grand revolving glass door entrance under a striped "
        "magenta-and-cream awning. On the rooftop, a HUGE vertical NEON SIGN reading 'DUKE' "
        "in bright pink-and-cyan neon tubes (clearly readable). Tiny palm tree in a planter "
        "beside the entrance. Warm sunset highlights on the upper-left wall, soft cool teal "
        "shadow on lower-right.\n\n"
        "BACKGROUND: SOLID PURE GREEN #00FF00 chroma fill behind the building, NO ground, NO "
        "scenery, NO sky, NO checkerboard. Building centered with 8% padding, 1:1 framing.\n\n"
        "Vice City sunset palette: hot pink, magenta, teal, warm orange, cream. NO muddy greys."
    ),
    'grocery': (
        "ISOMETRIC 3D building render, true 45-degree top-down 3/4 view, soft cel-shaded, "
        "Pixar-meets-GTA Vice City art style. Slightly chibi proportions.\n\n"
        "Subject: 'THE BREEZE' small corner GROCERY STORE / bodega, 1 story, square footprint "
        "about 2 tiles wide. Mint-teal walls with warm orange trim and a pastel-pink "
        "horizontal awning over the entrance. Two big front windows showing crates of fresh "
        "produce inside (oranges, watermelons, lemons), with stacked baskets of fruit out "
        "front. A small newspaper rack and a chalkboard 'OPEN' sign by the door. Above the "
        "awning a horizontal NEON SIGN that reads 'BREEZE' in cyan neon (clearly readable), "
        "with a small palm-leaf icon. Warm sunset highlight on the upper-left wall, soft pink "
        "rim light on right.\n\n"
        "BACKGROUND: SOLID PURE GREEN #00FF00 chroma fill behind the building, NO ground, NO "
        "scenery, NO sky, NO checkerboard. Building centered with 8% padding, 1:1 framing.\n\n"
        "Vice City sunset palette: hot pink, magenta, teal, warm orange, mint. NO muddy greys."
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

async def gen_one(bid, prompt):
    api_key = os.getenv('EMERGENT_LLM_KEY')
    chat = LlmChat(api_key=api_key, session_id=f'gyes-bldg-{bid}',
        system_message='You are a master isometric game-environment artist.')
    chat.with_model('gemini', 'gemini-3.1-flash-image-preview').with_params(modalities=['image', 'text'])
    text, images = await chat.send_message_multimodal_response(UserMessage(text=prompt))
    if not images: print(f'ERR no image for {bid}'); return
    out = Path(f'/app/frontend/public/bldg-{bid}.png')
    out.write_bytes(base64.b64decode(images[0]['data']))
    print(f'Saved {out}')
    chroma_key(out)

async def main():
    only = sys.argv[1:] if len(sys.argv) > 1 else list(BUILDINGS.keys())
    for bid in only:
        if bid not in BUILDINGS: continue
        try: await gen_one(bid, BUILDINGS[bid])
        except Exception as e: print(f'ERR {bid}: {e}')

if __name__ == '__main__':
    asyncio.run(main())
