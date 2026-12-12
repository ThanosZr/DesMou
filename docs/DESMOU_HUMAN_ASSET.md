# Driver · 0.45.0

The first build stage preserves the 0.44 source head. The final asset includes garments and hand data. Use both commands below.

## Source and licence

The head, its skin and its short hair derive from **MakeHuman system graphical assets**, released under **CC0 1.0**. The official licence distinguishes graphical data from the application's AGPL program code. DesMou uses graphical data and its own compiler; it does not incorporate MakeHuman program code.

- [Official licence, section C and output terms](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.md).
- [CC0 legal text](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md).
- [Official system asset pack and per-asset CC0 listing](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html).
- [System asset archive](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip), 280,737,770 bytes; HTTP Last-Modified 14 April 2024. The archive was read with bounded HTTP ranges to obtain only the selected source entries.

The system files name Data Collection AB, Joel Palmius and Jonas Hauquier as the asset copyright holders at the CC0 release in September 2020. These credits remain recorded even though CC0 does not require attribution.

## Exact input bytes

The mesh and morph data come from `makehumancommunity/makehuman` at commit `a8bc2d54ff0ac92e78ff71431b1023eda42bf482`. Paths below the repository's `makehuman/data/` directory:

| Source | SHA-256 |
|---|---|
| `3dobjs/base.obj` | `8e761e6624b8f54536409135d1636da63b32486a90d4897f84e121d144f6fb4c` |
| `targets/macrodetails/caucasian-male-young.target` | `70e228ba7164737dae664454394536fc5935fa48d333c1a97d77e2dc6eacc5f5` |
| `targets/macrodetails/universal-male-young-averagemuscle-averageweight.target` | `4ba5396ddabda448ece15650a566fbebfbb10239256ccb201e8f883429e12249` |

Archive entries:

| Source entry | SHA-256 |
|---|---|
| `skins/young_caucasian_male/young_lightskinned_male_diffuse.png` | `862a26e335e958b70534cb5f0d7c47ef30ab148a56c42b3e9da969cf76f12963` |
| `hair/short02/short02.obj` | `48f979114adfa712165a69cc55c45a70831af1fb3cba8e2a89120f0c87407b64` |
| `hair/short02/short02.mhclo` | `625736cdb73e6d094df6e5a2df18f371781f1d2cd37b0ae15795c5d7051c3ec2` |
| `hair/short02/short02_diffuse.png` | `47fe33831a3929567c733356dd66243116e05df2ace1f884ddca0080b728229f` |

The input hashes are checked by `tools/rebuild_driver_head.py`. The material files additionally carry their explicit CC0 statement: skin material SHA-256 `6eda60b07ff2afbde078a2535ef3913593d84e9de92b2eb76c30f396a181fe2e`; hair material SHA-256 `2ed04c8aad9c1a35d858ca72091525d32b1da3b61b5a031634dd528fd8530f6d`.

## Adaptation

The compiler applies the two graphical morph targets, selects anatomical head/neck faces, applies one Catmull–Clark subdivision, reshapes the neck boundary to enter the jacket collar, and preserves UV seams and averaged surface normals. The hair follows the supplied barycentric mapping. Helper objects and the rest of the source body are excluded. Both original 2048 × 2048 PNGs are embedded unchanged in the GLB. The PBR skin and masked hair are rendered locally. The two eyes use the anatomical joint positions from the source; their visible surfaces are assembled by DesMou.

The GLB contains 17,600 head vertices / 34,320 triangles and 1,794 hair vertices / 3,344 triangles. It is not a complete third-party human model: DesMou assembles the rest of the clothed body, limbs, hands and shoes and binds the head/neck surface into its common skeleton. Fingers keep a driving grip; this version has no independent finger animation, facial blendshapes or cloth simulation.

The intermediate `source.glb` is 8,322,720 bytes, SHA-256 `571903886c1d786b994e884fc590d36e40429110411c19c2ea33e374f4ced3ce`. Only the final 0.45 digest below is now allowlisted for this path. It has no external glTF resources, network URLs or personal input data. The asset is loaded with the existing scene progress tracker, and participates in the normal scene resource disposal.

## Rebuild

Place the seven checked inputs and [default_weights.mhw](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/rigs/default_weights.mhw) in one directory by basename. This additional CC0 system rig data has SHA-256 `0f3641d651ae3d00ad6b4ccee43142edb109d3bd909d27d9e4139ef1beed8625`. Run both stages in order.

```bash
python -m tools.rebuild_driver_head --sources /path/to/reviewed-sources --output /tmp/source.glb
python -m tools.tailor_driver --sources /path/to/reviewed-sources --head /tmp/source.glb --output web/ocean-drive/assets/human-head.glb
```

The development compiler uses NumPy. It is not a runtime dependency of the character in the browser. The default output path and the hashes above make the build reviewable. If source data or the compiler changes, review the rendered head and replace the recorded output digest deliberately.

The second stage selects clothed surfaces, remaps skin weights, derives sleeves, trousers and a hand mesh and packs them into the existing local GLB. The runtime mirrors the hand, binds the rig and adds pose corrections. The resulting `web/ocean-drive/assets/human-head.glb` is 9,082,112 bytes, SHA-256 `c25985260e0421bd8b9adcdc045444e2e520c42b9c64f454132837cb58535d3e`. Independent local recompilation reproduced the same digest. The final GLB uses embedded buffers and images. See [D465](DESMOU_STREET_045.md) for what the runtime actually simulates.
