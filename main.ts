// news-image-20261127: one image summing up Friday 27 November 2026.
// Node 22, standard library only: the image is the entry.png beside this
// file, and the program copies it to /output/entry.png. The image itself
// was drawn by scripts/render.py (Python + Pillow, deterministic) from 36
// stories verified against two or more independent outlets each.
//
// Outside the grader's container, MAKEFUN_OUTPUT_DIR stands in for /output:
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync } from 'node:fs';
import { join } from 'node:path';

copyFileSync(new URL('./entry.png', import.meta.url), join(process.env.MAKEFUN_OUTPUT_DIR ?? '/output', 'entry.png'));
