# Rendering CANchovy

Run from this directory. Tested with KiCad 10.0.8 and its STEP libraries, Blender 5.3.1 and Python 3.12 on Apple silicon. Set `KICAD` to your kicad-cli executable and `MODELS` to the KiCad 3dmodels folder if installed elsewhere.

```sh
sh export.sh
uv run --no-project --python 3.12 --with cadquery-ocp-novtk==8.0.1.2.0 prepare.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P render.py -- desk open hero assembly detail jumpers
```

Pass only the shot names you need. Add `draft` after `--` to write small previews to `.cache/` instead of replacing the PNGs in `../Images/`.

KiCad exports a GLB from a temporary copy of the board with legacy WRL paths redirected to STEP models. Open Cascade tessellates the two enclosure STEP files. Blender uses millimetres as scene units and preserves the common CAD origin. The case finish, pad plating and lighting are artistic choices. SW1 uses a simplified model because the TS-1187A is absent from the installed KiCad library.

Check the export log for missing parts after library upgrades. The material mapping in render.py follows KiCad's generated material indices for this board. Recheck those indices and the switch placement after a design change.

Add `save` to save editable Blender files alongside the intermediates in `.cache/`. Use `save scene-only` to skip rendering. Press Numpad 0 for the camera view.

The default renderer is Cycles on CPU. Pass `metal` to request Apple GPU acceleration. The first render may spend several minutes compiling shaders.

## Views

- `desk` and `open` use a procedural ESD mat, Blender's bundled interior HDRI and softboxes. The open assembly has two M4 socket head cap screws on the PCB mounting centres. The shanks are simplified for visualisation. Their length is illustrative.
- `hero` shows both configurations on a neutral background.
- `assembly`, `detail` and `jumpers` show the exploded case, USB end and underside configuration pads.

Both case models are used as supplied. No fasteners are shown in the recessed holes on the closed lid. The generated Blender scenes use millimetres directly for mesh coordinates, so the depth-of-field aperture settings are scaled accordingly.

### Lab scene details

The 85 mm camera uses millimetre scene coordinates. The side light and rear strip shape the reflections, with the interior HDRI filling the shadow side. The contact springs, shield stampings and component text are visual approximations based on the PCB layout and part values. Keep these coordinates in sync with future revisions. They do not change the mechanical or manufacturing files.

Check either saved lab scene from this folder with the following command.

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b .cache/desk.blend --python-exit-code 1 -P audit.py
```

The audit checks support clearances, light size, focus and colour settings, six-face meshes and simple material node graphs. These are visual checks, not mechanical validation.
