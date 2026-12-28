# Santa Hats v6 utility models

This Mac preview needs the full Source 2 Viewer GLB export, the matching project source/utility.json and source/hat.py, Python with NumPy and Pillow, and a C compiler from Xcode or its command-line tools. Keep game models and previews private. Start from an empty working directory with the two studio files together. Run the following on the same local machine used to build the mod.

```sh
mkdir -p models
"$S2V" -i "$VPK" --gltf_export_format glb -e vmdl_c -o "$PWD/models" --threads 4
python3 -B preview.py "$PROJECT/source" "$PWD/models" utility.png
```

The preview reads the packed vertex positions, normals and indices. Gray materials and approximated cap colors isolate fit and shape. The UI-only turret range markers are hidden. All four rows show the static bind pose. Transparency, game lighting, live animation and dynamic cloth effects are absent.
