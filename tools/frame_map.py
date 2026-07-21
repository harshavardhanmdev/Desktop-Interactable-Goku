"""Mapping from raw art into named animation frame lists.

Every pose comes from the two sprite sheets that share the same small pixel
style: the jump/fighting sheet and the Kamehameha sheet. The larger, different
looking single JPGs (normal, stance, white punch) are intentionally not used so
that Goku looks like one consistent character in every state.

SHEETS are multi frame JPGs sliced by the pipeline. ANIMATIONS pull specific
sliced indices from a sheet into a named clip. The index numbers come from the
debug contact sheets written to art/debug/ by prepare_assets.py. Sheet indices
9 (two merged figures) and 23 (a slice artifact) are unusable and never used.

"native" is a per family scale applied at render time so the two sheets, which
are drawn at slightly different resolutions, share a consistent on screen
height. The jump sheet is the reference at 1.0; the Kamehameha art is 1.15.
"""

N_JUMP = 1.0
N_KAME = 1.15

# No single pose JPGs are used any more; Goku is built entirely from the sheets.
SINGLES = {}

SHEETS = {
    "kame": {
        "file": "goku_kamehameha_but_more_pixels.jpg",
        "tol": 40,
        "close": 1,
        "min_area": 800,
        "row_tol": 60,
    },
    "jump": {
        "file": "goku_jump_anim.jpg",
        "tol": 30,
        "close": 2,
        "min_area": 1600,
        "row_tol": 70,
    },
}

ANIMATIONS = {
    # Charge then fire. Frame 0 ready, 1 cupped hands gathering, 2 thrust.
    "kamehameha": {"sheet": "kame", "frames": [0, 1, 2], "fps": 5, "loop": False, "native": N_KAME},

    # Calm standing breath loop, used for idle and as the resting pose.
    "idle": {"sheet": "jump", "frames": [13, 20], "fps": 1.6, "loop": True, "native": N_JUMP},

    # Fighting guard, used when poked.
    "stance": {"sheet": "jump", "frames": [0], "fps": 1, "loop": True, "native": N_JUMP},

    # Gentle stepping poses; the pet code adds a vertical bob on top.
    "walk": {"sheet": "jump", "frames": [10, 8, 13, 20], "fps": 6, "loop": True, "native": N_JUMP},

    # Full hop: crouch, spring up, apex, descend, absorb landing.
    "jump": {"sheet": "jump", "frames": [25, 17, 3, 22, 12], "fps": 11, "loop": False, "native": N_JUMP},

    # Single pose clips used as physics driven states.
    "crouch": {"sheet": "jump", "frames": [25], "fps": 1, "loop": True, "native": N_JUMP},
    "rise": {"sheet": "jump", "frames": [17], "fps": 1, "loop": True, "native": N_JUMP},
    "fall": {"sheet": "jump", "frames": [22], "fps": 1, "loop": True, "native": N_JUMP},
    "land": {"sheet": "jump", "frames": [12], "fps": 1, "loop": True, "native": N_JUMP},

    # A single forward punch, used for the Ultra Instinct easter egg.
    "punch": {"sheet": "jump", "frames": [28], "fps": 1, "loop": True, "native": N_JUMP},

    # Dangling while grabbed by the mouse.
    "dangle": {"sheet": "jump", "frames": [17, 3], "fps": 5, "loop": True, "native": N_JUMP},

    # Reaching poses for climbing the rope up a screen edge.
    "climb": {"sheet": "jump", "frames": [17, 12], "fps": 5, "loop": True, "native": N_JUMP},

    # Guard and punch combo for shadow boxing warmups.
    "shadowbox": {"sheet": "jump", "frames": [0, 21, 28, 2, 16, 28], "fps": 7, "loop": True, "native": N_JUMP},

    # Arms wide celebration.
    "celebrate": {"sheet": "jump", "frames": [6, 26], "fps": 4, "loop": True, "native": N_JUMP},
}
