"""Blender --python this_file -- --scene PROJECT_PATH [--output PROJECT_PATH]. No scene save/render by default."""
from pathlib import Path
import sys, argparse, json, bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from workspace_paths import ROOT, resolve_project_path
args = argparse.ArgumentParser()
args.add_argument('--scene', required=True)
args.add_argument('--output')
a = args.parse_args(sys.argv[sys.argv.index('--') + 1:])
source = resolve_project_path(a.scene)
bpy.ops.wm.open_mainfile(filepath=str(source))
output = resolve_project_path(a.output, False) if a.output else ROOT / '.runtime/relocated_previews' / source.stem / 'preview.png'
output.parent.mkdir(parents=True, exist_ok=True)
bpy.context.scene.render.filepath = str(output)
print('RELOCATED_NATIVE_SCENE_READY', json.dumps(dict(scene=str(source), render_output=str(output), original_file_saved=False)), flush=True)
