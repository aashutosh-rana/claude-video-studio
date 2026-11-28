import sys
from pathlib import Path

argv = sys.argv[sys.argv.index("--") + 1 :]
script, out_dir, frames, fps, samples = argv[0], argv[1], int(argv[2]), int(argv[3]), int(argv[4])
width, height = (int(argv[5]), int(argv[6])) if len(argv) > 6 else (1920, 1080)
sys.path.insert(0, str(Path(__file__).parent))

import bpy  # noqa: E402
import yvm_blender as yb  # noqa: E402

yb.reset(frames, fps, width=width, height=height, samples=samples)
code = Path(script).read_text()
exec(compile(code, script, "exec"), {"yb": yb, "bpy": bpy, "FRAMES": frames, "FPS": fps, "__name__": "__scene__"})
scene = bpy.context.scene
if scene.camera is None:
    yb.camera((120, -120, 70))
scene.frame_end = frames
scene.render.filepath = str(Path(out_dir) / "f_")
bpy.ops.render.render(animation=True)
