"""Mapping from raw art into named animation frame lists.

SINGLES are one pose JPGs. SHEETS are multi frame JPGs sliced by the pipeline.
ANIMATIONS pull specific sliced indices from a sheet into a named clip.

The index numbers come from the debug contact sheets written to art/debug/ by
prepare_assets.py, tuned by eye. The jump sheet is a grab bag of fighting and
airborne poses rather than a clean arc, so clips are assembled from poses that
read well together. Sheet indices 9 (two merged figures) and 23 (a slice
artifact) are unusable and are never referenced.

"native" is a per family scale applied at render time so sprites drawn at
different source resolutions share a consistent on screen height. The jump
sheet is the reference at 1.0; the standing JPGs are about 0.40; the small
kamehameha pixel art is about 1.15.
"""

# Source resolution families and their normalising scale.
N_JUMP = 1.0
N_STAND = 0.40
N_KAME = 1.15
N_UI = 0.30

SINGLES = {
    "idle": {"file": "goku_normal.jpg", "tol": 36, "close": 6, "native": N_STAND, "fps": 1},
    "stance": {"file": "goku_stance.jpg", "tol": 36, "close": 6, "native": N_STAND, "fps": 1},
    "ui_punch": {"file": "goku_white_punch.jpg", "tol": 40, "close": 8, "native": N_UI, "fps": 1},
}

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

    # Gentle stepping poses; the pet code adds a vertical bob on top.
    "walk": {"sheet": "jump", "frames": [10, 8, 13, 20], "fps": 6, "loop": True, "native": N_JUMP},

    # Airborne lean poses for flying across the screen.
    "fly": {"sheet": "jump", "frames": [18, 3, 22], "fps": 6, "loop": True, "native": N_JUMP},

    # Full hop: crouch, spring up, apex, descend, absorb landing.
    "jump": {"sheet": "jump", "frames": [25, 17, 3, 22, 12], "fps": 11, "loop": False, "native": N_JUMP},

    # Single pose clips used as physics driven states.
    "crouch": {"sheet": "jump", "frames": [25], "fps": 1, "loop": True, "native": N_JUMP},
    "rise": {"sheet": "jump", "frames": [17], "fps": 1, "loop": True, "native": N_JUMP},
    "fall": {"sheet": "jump", "frames": [22], "fps": 1, "loop": True, "native": N_JUMP},
    "land": {"sheet": "jump", "frames": [12], "fps": 1, "loop": True, "native": N_JUMP},

    # Dangling while grabbed by the mouse.
    "dangle": {"sheet": "jump", "frames": [17, 3], "fps": 5, "loop": True, "native": N_JUMP},

    # Reaching poses for climbing a vertical edge.
    "climb": {"sheet": "jump", "frames": [17, 12], "fps": 4, "loop": True, "native": N_JUMP},

    # Guard and punch combo for shadow boxing warmups.
    "shadowbox": {"sheet": "jump", "frames": [0, 21, 28, 2, 16, 28], "fps": 7, "loop": True, "native": N_JUMP},

    # Arms wide celebration, used after landing a big jump.
    "celebrate": {"sheet": "jump", "frames": [6, 26], "fps": 4, "loop": True, "native": N_JUMP},
}
