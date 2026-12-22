# Anno 117 Icon Renderer

An unofficial companion script for [Anno117BlenderTools](https://github.com/xormenter/Anno117BlenderTools) by xormenter. It renders selected Blender meshes into square, transparent PNG icon candidates using the add-on's existing preview camera and lighting, with added fill light.

**Download:** [anno117_icon_renderer.py](https://raw.githubusercontent.com/machax350/Anno117-Icon-Renderer/main/anno117_icon_renderer.py) (save the Python file; do not run it outside Blender).

## Features

- Four candidate views (0°, 90°, 180°, 270°) by default.
- 128 × 128 RGBA PNGs by default; 256 and 512 are optional.
- Handles multiple selected meshes, evaluated modifiers, original materials and world transforms.
- Adds adjustable fill lighting to soften dark shadows.
- Writes new images to a timestamped folder beside your saved .blend file.
- Does not save the source .blend or patch game files, CFGs, XMLs or textures.

## Requirements

- Blender 5.3 or later, as required by the original add-on.
- [Anno117BlenderTools v0.9.4](https://github.com/xormenter/Anno117BlenderTools/tree/v0.9.4), installed and enabled.
- A saved .blend containing the meshes you want to render.

The script calls internal preview functions of the add-on. Compatibility with other releases is not guaranteed. The original rendering workflow was used successfully for the William the Blue Hippo ornament; this generalized version is an experimental release.

## Usage

1. Open the .blend file. Save a working copy before trying the script.
2. In **Object Mode**, select only the visible mesh objects you want in the icon. Select every required part of a multi-part model; selecting only a parent Empty is not enough.
3. Switch to the **Scripting** workspace. Use **Open** in the Text Editor and open `anno117_icon_renderer.py`.
4. Run the script with the **Run Script** button (the triangle in the Text Editor).
5. Open the new `icon_previews_YYYYMMDD_HHMMSS_...` folder next to your .blend. Choose the PNG you prefer.

The render may take time. Avoid saving or editing the scene during rendering. The script attempts to restore temporary settings, objects, visibility and selection, even if rendering fails. It replaces Blender's current Render Result. If execution fails, inspect the Blender system console; partially rendered files may remain in the output folder. Reopen the saved working copy if the scene does not look right.

## Settings

Edit these constants near the top of the script:

| Setting | Default | Purpose |
| --- | --- | --- |
| SIZE | 128 | Square PNG size: 128, 256 or 512 |
| ANGLES | (0, 90, 180, 270) | Unique integer rotations around the world Z axis, 0–359 |
| FILL_ENERGY | 2.0 | Additional sunlight intensity, 0–10 |
| ENGINE | EEVEE | Uses the upstream preview engine; Workbench can be used explicitly and is also the upstream fallback |

Camera framing is provided by the upstream add-on. View orientation depends on the model's orientation in Blender. Workbench fallback may look different from EEVEE, especially for custom shaders and lighting. Check all generated icons before using them in a mod. Only selected mesh objects are supported, not arbitrary collection instances, animation, particles, or effects. The script does not install the icon into a mod or set asset metadata.

## Validation

The original script produced working icons in Blender 5.3.1 with the Anno 117 add-on. For this generalized release, the mesh-copy/material handling, scene cleanup and error path were tested in Blender 4.3.2. Four transparent 128 × 128 PNGs were also rendered using the v0.9.4 preview functions with adapted EEVEE and Cycles engine identifiers in that test environment. The .blend file remained byte-for-byte unchanged. The complete updated script has not yet been tested against the installed Blender 5.3+ extension; use a saved copy of your model.

## 日本語

Anno117BlenderToolsの既存のプレビュー機能を利用する補助スクリプトです。アドオン本体は同梱していません。

1. Blenderで作業用の .blend を別名保存する。
2. Object Mode でアイコンに表示するメッシュをすべて選択する。
3. Scripting → Text Editor → Open からスクリプトを開く。
4. Run Script（再生マーク）を押す。
5. .blend と同じ場所に生成されたフォルダから好みのPNGを選ぶ。

初期設定は128×128・4方向・透過PNGです。解像度、角度、補助光の明るさはスクリプト上部で変更できます。ゲームファイルは変更せず、.blendも自動保存しません。予期しない動作に備え、別名保存した作業用ファイルで実行してください。

## Credits and license

Created by machax, with AI-assisted development. Thanks to xormenter and contributors to [Anno117BlenderTools](https://github.com/xormenter/Anno117BlenderTools), whose internal preview renderer this helper calls. This is an independent companion, not an official part of the upstream add-on.

This script is released under GPL-3.0-only; see [LICENSE](LICENSE). The upstream add-on is distributed separately under its own GPL license. No game data, models, textures or upstream add-on code is bundled. Provided as-is, without warranty or a commitment to support future Blender or add-on updates.
