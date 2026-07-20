# Project 4 — Organize the Mess (The Files You Forgot)

## Problem
I had 82 screenshots sitting in a folder and honestly no clue if any of
them were duplicates. Since this task involves actually touching real
files, I wanted to find the duplicates and get rid of them without any
risk of losing something by mistake.

## AI Tool Used
Claude (Anthropic). 

## Prompts Used
- Started with: *"Find duplicate and near-duplicate photos, fingerprint
  with a perceptual hash, group matches, tell me how much space they
  take. Don't delete anything yet."*
- Then asked it to show me a delete plan and back everything up first,
  gave it the go-ahead after reviewing, and finally had it turn the
  whole thing into a reusable script.
- Later I compared it against the assignment instructions and realized
  it was only backing up the duplicate files themselves, not the whole
  folder, and only after it had already looked at everything. Had it fix
  that so a full backup happens first, before anything else runs.

## Safety Steps Followed (in order)
1. **Backup first** — the script copies the whole folder before doing
   anything else.
2. **Defined what "clean" means** — duplicates are images that look the
   same, not just files with identical bytes.
3. **Dry run by default** — it just prints what it found and what it
   would delete, unless you pass `--delete`.
4. **Checked the plan** — went through the actual filenames and sizes,
   including one case where two files were genuinely identical.
5. **Approved before deleting** — needs `--delete` plus typing `yes`.
6. **Double-checked after** — confirmed the file count dropped the right
   amount (77 to 74), and the sorting step never touches the original
   folder at all.

## What the Script Found
- 77 real images out of the original 82 (5 weren't image files).
- 3 groups of duplicates/near-duplicates, 6 files total.
- One pair was an exact duplicate. The other two were near-identical but
  not byte-for-byte the same — those would've slipped past a basic hash
  check.
- Kept the biggest file in each group, deleted the other 3, and got back
  about 3.51 MB.
- Made a copy of the remaining 74 photos sorted newest to oldest, so I
  can scroll through and see everything at a glance.

## What Worked / What Didn't
- Using a perceptual hash instead of just comparing files byte-by-byte
  was the right move — it caught duplicates that weren't identical files
  but looked the same.
- Making it show me the plan first and wait for approval meant I actually
  caught the one tricky case (two truly identical files) instead of the
  script just picking one for me.
- The one thing I got wrong at first: my backup only covered the files
  it had already flagged, and it happened partway through, not right at
  the start. The assignment wanted a full backup before anything else
  runs, so I went back and fixed that.

## Final Result
Started with 82 screenshots, found 3 duplicate groups, deleted 3 files,
freed up about 3.51 MB, and ended up with a sorted copy I can quickly
scan. The original folder was never touched.

## What I Learned
Backing up only the stuff you've already decided is safe isn't the same
as backing everything up before you even start looking — the backup has
to come first, no exceptions.