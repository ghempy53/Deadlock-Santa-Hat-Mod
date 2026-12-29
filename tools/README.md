# Build and verify R10

Run these commands from the repository root. A player only needs the [VPK](../README.md#install-on-windows). Developers need Git LFS, Python 3.9–3.12, Node 20+, Modlock v0.1.150 and Source 2 Viewer CLI. The example assumes the two binaries are on PATH. You can set the variables to their absolute paths instead.

```sh
git lfs install --local
git lfs pull
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
export MODLOCK="$(command -v modlock)" MODLOCK_NO_UPDATE_CHECK=1
export S2V="$(command -v Source2Viewer-CLI)"
mkdir -p build private
```

## Local tests

```sh
python3 -B -m unittest discover -s source -v
node --test tools/*.test.cjs
python3 -B tools/fixture.py build/fixtures
node tools/test_export.cjs build/fixtures
python3 -B tools/smoke.py
```

The fixtures exercise raw, LZ4 and Zstandard archives and relocated hero paths. The smoke test builds a temporary standalone model and particle. Gameplay uses appended model draws.

## Export inputs on Windows

Open each saved HTML file from [exporters](../exporters/) in a browser. In Steam, use **Deadlock → Manage → Browse local files**. In the exporter choose all the VPKs directly in `game\citadel`, including `pak01_dir.vpk` and the numbered chunks. Save the three ZIPs outside the game. Keep them under `private/` on the build machine. The exporters read local files only.

| Offline page | Expected input | Regenerate with |
| --- | --- | --- |
| [Heroes v2](../exporters/Export%20Deadlock%20Heroes%20v2.html) | `deadlock-hero-models.zip` | `python3 tools/export.py` |
| [Forms](../exporters/Export%20Deadlock%20Forms.html) | `deadlock-forms.zip` | `python3 tools/forms_export.py` |
| [Utility v2](../exporters/Export%20Deadlock%20Utility%20v2.html) | `deadlock-utility-v2.zip` | `python3 tools/utility_export.py` |

The older Silver-only page is a diagnostic fixture. The Forms page already includes the wolf. The hero exporter embeds fzstd 0.1.1 with its MIT notice in [roster.js](roster.js).

## Rebuild and compare

The builder checks the roster, equipped abilities, model paths and individual SHA-256 values. A changed source needs inspection. The example writes a fresh build and keeps the tracked VPK intact.

```sh
set -e
HEROES="$PWD/private/deadlock-hero-models.zip"
FORMS="$PWD/private/deadlock-forms.zip"
UTILITY="$PWD/private/deadlock-utility-v2.zip"
WORK=$(mktemp -d "$PWD/build/r10.XXXXXXXX")
cp -R source "$WORK/"
python3 -B "$WORK/source/build.py" --input "$HEROES" --forms "$FORMS" \
  --utility "$UTILITY" --fits "$WORK/source/fits.json"
VPK="$WORK/deadlock-santa-hats-r10.vpk"
python3 -B tools/verify_original.py "$VPK" "$HEROES" "$FORMS" "$UTILITY"
python3 -B tools/verify_export.py "$VPK" source/fits.json
python3 -B tools/verify_motion.py "$VPK" "$HEROES" source/fits.json "$FORMS" "$UTILITY"
python3 -B source/verify_lanes.py "$HEROES" source/fits.json
python3 -B source/verify_lanes.py "$FORMS" source/forms.json
python3 -B source/verify_lanes.py "$UTILITY" source/utility.json
"$S2V" -i "$VPK" --test --threads 4
shasum -a 256 "$VPK"
cmp "$VPK" deadlock-santa-hats-r10.vpk
```

For a previously verified pair of model-only archives, set HEROES and FORMS to the two corresponding paths under `private/models-r5/` and add `--model-cache` to the build command. This mode requires the exact path lists and SHA-256 values pinned in the v5 tables. It still requires the complete utility ZIP. The builder packs twice. For release review, also repeat the entire build in a fresh WORK directory.

## Inspect fit

Use the [motion audit](motion/README.md) to export full GLBs and test the moving fold. On macOS, use a C++17 compiler for the additional 14-angle exposure probe. Its default input is the local model cache. With the full ZIPs in `private/`, pass `--cache private`. Read lower-hem contact separately from visible crossings above the fur.

```sh
python3 -B tools/verify_contacts.py "$MODELS" --cache private --utility "$UTILITY" > "$MODELS/contacts.json"
sh tools/motion/run.sh --poses "$VPK"
python3 -B tools/verify_chess.py "$MODELS" > "$MODELS/chess.json"
```

For a private preview of the four utility attachments follow the [utility studio instructions](studio/README.md).
