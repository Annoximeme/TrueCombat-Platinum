# Third-person grip tools

These check that every soldier holds a two-handed gun by its handguard in third person, in every animation row and every blend between rows. The game's support-hand IK (`game_src/native/tcp_gripik_math.h`, `tcp_gripik_cg.h`) does the same steps as `ik.py` here, so the audit proves the result before anything is built.

| File | Purpose |
| --- | --- |
| `grip_audit.py` | Audit of every two-handed world model against every row and blend a rifleman can show. Use `--ik` to solve the arm first, as the game does, `--gate` to fail on any held sample, and `--selftest` for known-bad and known-good cases. |
| `grip_fade.py` | How the hand leaves and rejoins the gun around reloads, raises and the prone switch. It replays the game's fade and fails on a flick faster than 1.5 times the row's own hand move, or on a palm passing through the gun. |
| `grip_sheet.py` | Writes `scripts/grip3p.txt` (one support-hand spot per world model, plus the palm line) and `scripts/grip3p_rows.txt` (row weights) for `zz_platinum_grip3p.pk3`, with contact sheets for review. |
| `ik.py` | Reference support-hand IK. `ik_selftest.py` checks it on synthetic arms, with no game data needed. |
| `anim.py`, `skel.py`, `md3lib.py`, `gunshape.py`, `vfs.py` | Game data readers: the animation script and rows (including the Remastered sprint row), MDM/MDX bone maths as the engine does it, MD3 world models, the gun's underside and support band, and pk3 lookup in game order. |

## Running

```sh
python3 tools/grip/grip_audit.py --etmain <etmain> --tcetest <tcetest> --native game_src/native --selftest
python3 tools/grip/grip_audit.py --etmain <etmain> --tcetest <tcetest> --native game_src/native \
        --sheet <scripts/grip3p.txt> --ik --gate --out grip-audit
python3 tools/grip/grip_fade.py  --etmain <etmain> --tcetest <tcetest> --native game_src/native \
        --sheet <scripts/grip3p.txt> --out grip-fade
```

`<etmain>` and `<tcetest>` may hold pk3 files or folders of extracted pk3s named like the pk3. Exit codes: 0 pass, 1 a gated sample failed, 2 the self-test failed or the input is broken.

The kit gate runs these in its `grip` step (`tools/ci/kit-gate.sh`). The `Grip tools` workflow runs the data-free self-tests on every change here.

## Changing a gun or an animation

A new or remodelled two-handed gun needs a sheet entry: run `grip_sheet.py`, review the contact sheet, and rebuild `zz_platinum_grip3p.pk3`. A new row where the support hand stays on the gun needs weight 1 in `grip3p_rows.txt`. Rows not listed keep their own hand (weight 0). The kit gate fails until both are right.
