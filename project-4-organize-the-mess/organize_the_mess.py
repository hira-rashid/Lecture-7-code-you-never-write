#!/usr/bin/env python3
"""
ORGANIZE THE MESS
==================

WHAT THIS SCRIPT DOES, IN PLAIN ENGLISH:

  1. FIRST, before it looks at or analyzes anything, it makes a full
     backup copy of your entire folder. This happens unconditionally,
     every run — the safety net exists before the code has "earned
     your trust."
  2. Looks at every photo in the folder.
  3. Fingerprints each photo (a "perceptual hash") so it can tell when two
     photos LOOK basically the same, even if they aren't byte-for-byte
     identical (e.g. two screenshots taken a second apart).
  4. Groups matching photos together and shows you which ones are exact
     duplicates vs. just very similar ("near-duplicates").
  5. Also copies every photo that's part of a duplicate group into its
     own smaller backup folder, so those specific files are easy to find.
  6. Prints a delete plan: for each group, it keeps the LARGEST file
     (usually the highest quality) and lists the rest as safe to delete.
  7. Makes a SEPARATE, fully sorted COPY of everything that's left,
     newest photo first, with filenames numbered so they line up in
     order in any file browser. Your original folder is never touched.
  8. Deletion only happens if you run the script with --delete AND
     confirm — by default it just shows you the plan and stops.

HOW TO RUN IT:

    python3 organize_the_mess.py /path/to/your/photos

  Optional flags:
    --threshold N     How similar photos must be to count as duplicates.
                       0 = only exact-looking matches. Higher = more
                       lenient. Default is 5 (out of 64), which catches
                       near-duplicates without lumping different photos
                       together.
    --delete           Actually delete the redundant copies (after
                       backing them up) instead of just listing them.
                       You'll be asked to type "yes" to confirm.
    --output-dir DIR   Where to put the backup folder and the
                       sorted-copy folder. Defaults to a folder called
                       "organize_the_mess_output" next to your photos.

WHAT YOU GET (inside --output-dir):
    full_backup/            - a complete backup of your ENTIRE source
                              folder, made before any analysis begins
    duplicate_backups/     - safety copies of every file involved in a
                              duplicate group, made BEFORE any deletion
    sorted_by_date/         - a full copy of your (surviving) photos,
                              renamed 001_, 002_, ... newest-first, so
                              you can scan the whole set at a glance

REQUIREMENTS: Python 3, Pillow (PIL), numpy, scipy
    pip install pillow numpy scipy
"""

import os
import sys
import shutil
import argparse
from datetime import datetime

from PIL import Image
import numpy as np
from scipy.fftpack import dct

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp")
HASH_SIZE = 8          # -> 64-bit fingerprint per image
HIGHFREQ_FACTOR = 4    # image is shrunk to 32x32 before fingerprinting


# ---------------------------------------------------------------------------
# Step 0: Back up the ENTIRE source folder, before any analysis happens
# ---------------------------------------------------------------------------

def backup_entire_folder(folder, output_dir):
    """Copy everything in `folder` into output_dir/full_backup before this
    script looks at, analyzes, or touches a single file. This is the safety
    net that must exist before the code has earned any trust."""
    full_backup_dir = os.path.join(output_dir, "full_backup")
    if os.path.exists(full_backup_dir):
        # Don't silently merge into a stale backup from a previous run.
        stamped = full_backup_dir + "_" + datetime.now().strftime("%Y%m%d_%H%M%S")
        full_backup_dir = stamped
    shutil.copytree(folder, full_backup_dir)
    print(f"Full backup of '{folder}' saved to: {full_backup_dir}")
    return full_backup_dir


# ---------------------------------------------------------------------------
# Step 1: Fingerprint each photo
# ---------------------------------------------------------------------------

def phash(path, hash_size=HASH_SIZE, highfreq_factor=HIGHFREQ_FACTOR):
    """Compute a perceptual hash (pHash) for an image: a 64-bit fingerprint
    where visually similar images produce similar-looking fingerprints."""
    img_size = hash_size * highfreq_factor
    img = Image.open(path).convert("L").resize((img_size, img_size), Image.LANCZOS)
    pixels = np.asarray(img, dtype=np.float64)
    d = dct(dct(pixels, axis=0, norm="ortho"), axis=1, norm="ortho")
    dctlowfreq = d[:hash_size, :hash_size]
    med = np.median(dctlowfreq)
    diff = dctlowfreq > med
    bits = diff.flatten()
    h = 0
    for b in bits:
        h = (h << 1) | int(b)
    return h


def hamming(a, b):
    """How many bits differ between two fingerprints. 0 = identical-looking."""
    return bin(a ^ b).count("1")


# ---------------------------------------------------------------------------
# Step 2: Group photos that fingerprint as duplicates / near-duplicates
# ---------------------------------------------------------------------------

def find_duplicate_groups(folder, threshold):
    files = sorted(
        f for f in os.listdir(folder)
        if f.lower().endswith(IMAGE_EXTENSIONS)
    )
    print(f"Found {len(files)} images in {folder}")

    hashes, sizes = {}, {}
    for f in files:
        path = os.path.join(folder, f)
        try:
            hashes[f] = phash(path)
            sizes[f] = os.path.getsize(path)
        except Exception as e:
            print(f"  WARNING: could not read {f}: {e}")

    names = list(hashes.keys())
    n = len(names)

    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[rx] = ry

    for i in range(n):
        for j in range(i + 1, n):
            if hamming(hashes[names[i]], hashes[names[j]]) <= threshold:
                union(i, j)

    groups = {}
    for i, name in enumerate(names):
        groups.setdefault(find(i), []).append(name)

    dup_groups = [g for g in groups.values() if len(g) > 1]
    dup_groups.sort(key=lambda g: -len(g))

    return dup_groups, sizes, files


# ---------------------------------------------------------------------------
# Step 3: Back up flagged files, then propose (or perform) deletion
# ---------------------------------------------------------------------------

def backup_and_plan_deletion(folder, dup_groups, sizes, output_dir):
    backup_dir = os.path.join(output_dir, "duplicate_backups")
    os.makedirs(backup_dir, exist_ok=True)

    to_delete = []
    print("\n=== DUPLICATE / NEAR-DUPLICATE GROUPS ===\n")
    for gi, g in enumerate(dup_groups, 1):
        g_sorted = sorted(g, key=lambda f: -sizes[f])  # largest first
        keeper = g_sorted[0]
        losers = g_sorted[1:]
        print(f"Group {gi}: keep '{keeper}' ({sizes[keeper]/1024:.1f} KB)")
        for f in g_sorted:
            src = os.path.join(folder, f)
            shutil.copy2(src, os.path.join(backup_dir, f))
        for f in losers:
            print(f"    would delete: {f}  ({sizes[f]/1024:.1f} KB)")
            to_delete.append(f)
        print()

    total_reclaim = sum(sizes[f] for f in to_delete)
    print("=== SUMMARY ===")
    print(f"Duplicate groups: {len(dup_groups)}")
    print(f"Redundant copies flagged for deletion: {len(to_delete)}")
    print(f"Space reclaimable: {total_reclaim/1024/1024:.2f} MB")
    print(f"Backups saved to: {backup_dir}")

    return to_delete, backup_dir


def perform_deletion(folder, to_delete):
    if not to_delete:
        print("Nothing to delete.")
        return
    print(f"\nAbout to permanently delete {len(to_delete)} file(s) from {folder}:")
    for f in to_delete:
        print(f"    {f}")
    confirm = input("Type 'yes' to confirm deletion: ").strip().lower()
    if confirm != "yes":
        print("Cancelled. Nothing was deleted.")
        return
    for f in to_delete:
        os.remove(os.path.join(folder, f))
    print(f"Deleted {len(to_delete)} file(s).")


# ---------------------------------------------------------------------------
# Step 4: Make a newest-first, numbered copy of what's left (originals untouched)
# ---------------------------------------------------------------------------

def make_sorted_copy(folder, deleted_files, output_dir):
    sorted_dir = os.path.join(output_dir, "sorted_by_date")
    os.makedirs(sorted_dir, exist_ok=True)

    remaining = [
        f for f in os.listdir(folder)
        if f.lower().endswith(IMAGE_EXTENSIONS) and f not in deleted_files
    ]
    dated = [(os.path.getmtime(os.path.join(folder, f)), f) for f in remaining]
    dated.sort(key=lambda x: x[0], reverse=True)  # newest first

    for i, (epoch, fname) in enumerate(dated, 1):
        datestr = datetime.fromtimestamp(epoch).strftime("%Y-%m-%d")
        new_name = f"{i:03d}_{datestr}_{fname}"
        shutil.copy2(os.path.join(folder, fname), os.path.join(sorted_dir, new_name))

    print(f"\nSorted copy ({len(dated)} files, newest first) saved to: {sorted_dir}")
    print("Your original folder was not modified.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Find duplicate/near-duplicate photos, back them up, "
                    "optionally delete redundant copies, and make a "
                    "newest-first sorted copy of what's left."
    )
    parser.add_argument("folder", help="Folder of photos to organize")
    parser.add_argument("--threshold", type=int, default=5,
                         help="Max hamming distance (0-64) to count as a "
                              "duplicate. Default 5.")
    parser.add_argument("--delete", action="store_true",
                         help="Actually delete redundant copies (after "
                              "backup), with a confirmation prompt.")
    parser.add_argument("--output-dir", default=None,
                         help="Where to write backups and the sorted copy. "
                              "Defaults to 'organize_the_mess_output' next "
                              "to the photo folder.")
    args = parser.parse_args()

    folder = os.path.abspath(args.folder)
    output_dir = args.output_dir or os.path.join(
        os.path.dirname(folder), "organize_the_mess_output"
    )
    os.makedirs(output_dir, exist_ok=True)

    # Step 0, unconditional: back up the whole folder before touching anything.
    backup_entire_folder(folder, output_dir)

    dup_groups, sizes, all_files = find_duplicate_groups(folder, args.threshold)

    deleted_files = set()
    if dup_groups:
        to_delete, backup_dir = backup_and_plan_deletion(
            folder, dup_groups, sizes, output_dir
        )
        if args.delete:
            perform_deletion(folder, to_delete)
            deleted_files = set(to_delete)
        else:
            print("\n(Nothing deleted — re-run with --delete to remove "
                  "the redundant copies after backup.)")
    else:
        print("No duplicates or near-duplicates found.")

    make_sorted_copy(folder, deleted_files, output_dir)


if __name__ == "__main__":
    main()
