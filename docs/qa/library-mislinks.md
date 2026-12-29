# Library mislinks and inflated research counts (QA, Dec 29 2026)

## What is wrong
- The `library` function sends each problem's plain query to OpenAlex `search`, a loose relevance search, and links and counts everything it returns. Nothing checks that a paper is about the goal.
- **Links** (`node_papers`). Fusion has 6,343 links:
  - about 3% use another sense of "fusion" (sensor, data, feature or image fusion; spinal fusion; fusion protein);
  - 1,313 name no core fusion word, and about half of a random sample of 25 were off-topic (stellar lithium, photonics, smart grids);
  - estimate: 10-13% of Fusion's links are wrong.
- Example: AdaDyn-SLAM (W7223664260) matched Fusion b1.5 on "fusion" plus "inertial" (visual-inertial).
- **Public counts** (`node_field_years`, used by the goal page's research bars and by Plus `papers_last` and growth) come from the same queries. Example: Fusion b5.4 "fusion power grid integration": OpenAlex's top 200 results are smart grids and solar PV.

## Fix
- **A. Anchored queries:** `(goal anchor) AND (problem query) NOT (other senses)`, for both links and counts. Lists for all 32 goals: `library-anchors.json`.
- **B. Link-time check:** link a paper only if its title or abstract contains an anchor term and no exclusion phrase.
- **C. Outlier guard:** hold back any problem whose yearly count is more than 10x its goal's median until reviewed.
- **Refresh must replace, not add:** the library upserts links and never removes old ones. A re-link has to delete a node's links that the new search no longer returns, or the mislinks stay.
- Data now:
  - `setup/qa-library-mislinks-2026-12-29.sql` removes 96 precise mislinks;
  - `setup/qa-field-outliers-2026-12-29.sql` is the stopgap for C: 36 problems on active goals held back.
  - Both back up first and have an undo.

## Dry count, 2025 papers: stored vs anchored query
Live OpenAlex, Dec 29. Fusion b1.1 and b2.2 are controls, real problems that should barely change.

| Goal | Problem | Stored 2025 | Anchored 2025 | Goal median |
|---|---|---|---|---|
| brain-computer-interfaces | b2.4 | 27,183 | 1,909 | 404 |
| brain-computer-interfaces | b4.4 | 5,004 | 1,173 | 404 |
| brain-computer-interfaces | b5.5 | 3,630 | 1,082 | 404 |
| clean-air | b2.3 | 28,295 | 14,308 | 1,492 |
| clean-air | b6.1 | 27,737 | 16,001 | 1,492 |
| clean-air | b6.2 | 30,440 | 23,152 | 1,492 |
| clean-orbits | b1.3 | 3,682 | 517 | 74 |
| clean-water | b4.2 | 37,702 | 11,211 | 1,816 |
| end-tuberculosis | b3.2 | 8,716 | 8,731 | 806 |
| fusion | b1.1 | 118 | 112 | 500 |
| fusion | b1.4 | 11,599 | 517 | 500 |
| fusion | b2.2 | 405 | 388 | 500 |
| fusion | b5.2 | 6,997 | 396 | 500 |
| fusion | b5.4 | 29,686 | 1,405 | 500 |
| grid-storage | b2.4 | 37,693 | 25,686 | 4,446 |
| grid-storage | b6.1 | 42,401 | 19,097 | 4,446 |
| human-connectome | b1.2 | 5,020 | 4,517 | 180 |
| human-connectome | b4.3 | 4,715 | 2,025 | 180 |
| humanoid-robots | b2.4 | 18,113 | 18,113 | 1,370 |
| humanoid-robots | b3.4 | 15,385 | 15,306 | 1,370 |
| life-beyond-earth | b1.3 | 56,064 | 1,677 | 74 |
| life-beyond-earth | b6.3 | 9,288 | 356 | 74 |
| mars | b3.1 | 3,119 | 39 | 116 |
| moon-base | b2.2 | 3,119 | 403 | 98 |
| quantum-internet | b6.1 | 7,284 | 2,370 | 842 |
| quantum-internet | b6.5 | 10,908 | 1,956 | 842 |
| restore-coral-reefs | b6.3 | 3,628 | 3,916 | 287 |
| restore-sight | b5.2 | 6,710 | 3,460 | 566 |
| restore-sight | b5.3 | 5,652 | 4,948 | 566 |
| restore-sight | b6.4 | 25,617 | 10,683 | 566 |
| room-temperature-superconductors | b5.1 | 6,580 | 5,185 | 356 |
| slow-aging | b2.2 | 122,296 | 107,352 | 3,149 |
| slow-aging | b5.1 | 28,275 | 23,467 | 3,149 |
| slow-aging | b5.3 | 27,949 | 18,131 | 3,149 |
| solid-state-batteries | b5.3 | 31,359 | 9,028 | 3,604 |
| space-solar-power | b4.2 | 13,992 | 125 | 1,504 |
| space-solar-power | b5.3 | 15,036 | 106 | 1,504 |
| space-solar-power | b6.2 | 19,962 | 224 | 1,504 |
| useful-quantum-computing | b5.1 | 19,651 | 7,562 | 1,752 |

Notes:
- **Mars b3.1** stores 3,119, but its live query gives 48. 3,119 is exactly moon-base b2.2's number, so this is likely a write or key bug in the counts.
- **Still large after anchoring:** slow-aging b2.2 (107k), humanoid b2.4 and b3.4, tuberculosis b3.2, coral b6.3. They may be genuinely big fields, or their problem query is too generic. They need a tighter problem query, not just an anchor.
