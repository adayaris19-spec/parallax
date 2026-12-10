# Shorts: sections and chats (the board)

Every chat working on the short videos reads `docs/shorts/HANDBOOK.md`, then this board, then its own section file. The Manager chat keeps this board; `docs/CHATS.md` lists every Parallax chat. In the Claude app, every shorts chat's name starts with "Parallax · Shorts ·" and carries the tags `parallax-team` and `parallax-shorts`, plus a section tag (`shorts-space`, `shorts-earth`, ...). Times are UTC+1.

## Sections (similar goals share sources and skills)

| Section | Goals | File | Chat now |
|---|---|---|---|
| Space | Moon base, Mars | `space.md` | Shorts · Space · Moon base |
| Earth, oceans and climate | coral reefs, clean water, desalination, clean air, carbon removal, feeding 10 billion | `earth.md` | Shorts · Earth · Coral reefs |
| Energy and new physics | fusion, grid storage, solid-state batteries, superconductors, quantum computing | `energy.md` | none yet |
| Infectious disease | HIV, malaria, tuberculosis, pandemics | `infections.md` | none yet |
| Brain, nerves and senses | brain implants, spinal cord, sight, Alzheimer's, depression | `brain.md` | none yet |
| Medicine and long life | cancer blood test, type 1 diabetes, lab-grown organs, slowing aging | `medicine.md` | none yet |

Sections without a chat start once the owner approves the first videos of Space and Earth. The look and recipes are proven there first, so mistakes aren't repeated across 26 goals.

## Chats

| Chat | Job | Edits |
|---|---|---|
| Parallax · Manager (`session_011LtQFHgkt9dr9DqDsA6GE6`) | Runs all chats: this board, the handbook, `docs/CHATS.md`, starting and retiring chats. All shorts chats report to it | `HANDBOOK.md`, `sections/README.md`, `docs/CHATS.md` |
| Parallax · Shorts · Moon base video 1 (`session_011LtQFGpxiVmpk3NdnWbNfF`) | The old coordinator. Only Moon base video 1: waits for the owner's verdict on render 58, saves it if approved, then retires | `sections/space.md` row 1 |
| Parallax · Shorts · Pipeline (`session_011LtQFFqjpfeBZNxnJBkoik`) | Shared code: template, gates, recipes, render and save workflows. Makes no goal videos | `sections/pipeline.md`, `tools/shorts/` core, workflows, skill |
| Parallax · Shorts · Space · Moon base (`session_011LtQFGm4KSXJsQ1GbXCB7z`) | Moon base videos 2–6 | `sections/space.md`, `tools/shorts/plans/moon-base/` |
| Parallax · Shorts · Earth · Coral reefs (`session_011LtQFGFeVQXNWkNvJYmKZK`) | Coral reef videos 1–6 | `sections/earth.md`, `tools/shorts/plans/restore-coral-reefs/` |
| Retired · Shorts · Old pipeline chat | Retired Dec 9 (history too long); its work is on this branch | nothing |

One chat works on one goal: its 6 videos are written together so they don't repeat clips or angles. When a goal is done, its section's next goal starts in a fresh chat that reads the section file.
