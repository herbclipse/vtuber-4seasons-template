"""Generate rig part images with the Codex CLI image tool, in parallel. Usage: gen.py [name ...]"""
import subprocess, sys, shutil, glob, os
from concurrent.futures import ThreadPoolExecutor
W = os.path.dirname(os.path.abspath(__file__))
B = os.path.expanduser('~/.gemini/antigravity/brain/5f2fccbd-24be-4cc9-a4fb-7b9f6bc092cd')
os.makedirs(f'{W}/out', exist_ok=True)
for s in ('spring', 'summer', 'autumn', 'winter'):
    if not os.path.exists(f'{W}/outfit_{s}.jpg'):
        shutil.copy(glob.glob(f'{B}/outfit_{s}_*.jpg')[0], f'{W}/outfit_{s}.jpg')
if not os.path.exists(f'{W}/bald.png'):
    shutil.copy(f'{W}/out/01_bald.png', f'{W}/bald.png')

COMMON = ('Use your built-in image generation tool (not code, not SVG, not PIL drawing) to EDIT the attached image and save the '
          'result as the given 1024x1024 PNG path. Do nothing else. This is a part layer for 2D VTuber rigging: keep the SAME '
          'character, SAME framing/scale/pixel positions on the canvas, SAME black ink line weight and flat anime style as the '
          'attached image. The background must be one perfectly flat pure chroma green (#00FF00) with no gradient, no shadow, '
          'no texture. No text, no extra objects. When done print the saved path.')
OUTFIT = ('Keep ONLY the neck and the body wearing this outfit: the complete neck drawn all the way up (a full neck column with a '
          'rounded top end, as it would look with the head removed), shoulders and the clothes exactly as they are, same colours. '
          'If there is a scarf or collar keep it complete, in front of the neck. REMOVE the whole head, face, ears and ALL hair '
          'entirely (chroma green there, including hair strands that hang over the shoulders: repaint the clothes underneath '
          'them). Body stays at exactly the same position and size.')
TASKS = {
    '02_hair_front': ('source.jpg', 'Keep ONLY the front hair: the bangs and the two side locks that hang in front of the face, ears and shoulders, drawn as complete closed shapes with their own black outlines and solid white fill (also where they previously overlapped the face). Remove the face, ears, neck, body, clothes and the hair behind the head entirely; those areas become chroma green. Hair stays exactly where it is in the original.'),
    '03_hair_back': ('source.jpg', 'Keep ONLY the back hair: the whole mass of hair that is behind the head and neck, drawn as ONE complete closed shape (the full bob silhouette from the top of the crown down to the hair tips, including the area that the head and neck used to cover, filled solid white with a few interior strand lines and a black outline). Remove the face, ears, neck, body, clothes and the front bangs/side locks entirely; chroma green there. Same position and size as in the original.'),
    '04_head': ('bald.png', 'Keep ONLY the bald head with both ears: complete skull, forehead, cheeks, jaw and chin with black outline and the same flat skin fill, and both complete ears. REMOVE the eyes, eyebrows, nose, mouth and blush so the face is blank skin. REMOVE the neck, shoulders and clothes entirely (chroma green below the jaw line). Head stays at exactly the same position and size.'),
    '05_body': ('bald.png', 'Keep ONLY the neck and the body: the complete neck drawn all the way up (a full neck column with its top end rounded, as it would look with the head removed), the shoulders and the t-shirt exactly as they are. REMOVE the whole head, ears and face entirely (chroma green there). Body stays at exactly the same position and size.'),
    '06_bangs': ('hair_front_in.png', 'This image is the front hair of an anime character on chroma green. Keep ONLY the bangs: the fringe covering the forehead from the top of the head down to the eyebrow/eye level (the centre spiky strands and the hair on top of the head). REMOVE the two long side locks that hang down beside the cheeks (everything of the left and right locks below eye level becomes chroma green). Finish the bangs as a complete closed shape with black outline and white fill, including the parts the side locks overlapped. Same position and size.'),
    '07_side_L': ('hair_front_in.png', 'This image is the front hair of an anime character on chroma green. Keep ONLY the long side lock on the LEFT side of the image (the lock hanging down beside the cheek on the left half of the picture, from the temple at the top down to its tips near the shoulder). REMOVE the bangs/fringe over the forehead, the top of the head, and the entire lock on the right side of the image (chroma green there). Finish the lock as one complete closed shape with black outline and white fill; extend its top end upward so its root is a rounded shape that would be hidden under the bangs. Same position and size.'),
    '08_side_R': ('hair_front_in.png', 'This image is the front hair of an anime character on chroma green. Keep ONLY the long side lock on the RIGHT side of the image (the lock hanging down beside the cheek on the right half of the picture, from the temple at the top down to its tips near the shoulder). REMOVE the bangs/fringe over the forehead, the top of the head, and the entire lock on the left side of the image (chroma green there). Finish the lock as one complete closed shape with black outline and white fill; extend its top end upward so its root is a rounded shape that would be hidden under the bangs. Same position and size.'),
    **{f'outfit_{s}': (f'outfit_{s}.jpg', OUTFIT) for s in ('spring', 'summer', 'autumn', 'winter')},
}

def run(name):
    img, req = TASKS[name]
    prompt = f'{COMMON}\n\nOutput file: ./out/{name}.png\n\nEdit request: {req}\n'
    r = subprocess.run(['codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-i', img, '-'],
                       input=prompt, text=True, capture_output=True, cwd=W, timeout=900)
    open(f'{W}/log_{name}.txt', 'w').write(r.stdout + r.stderr)
    return name, r.returncode, os.path.exists(f'{W}/out/{name}.png')

names = sys.argv[1:] or list(TASKS)
with ThreadPoolExecutor(4) as ex:
    for res in ex.map(run, names):
        print(res, flush=True)
