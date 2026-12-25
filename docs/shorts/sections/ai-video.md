# AI video (Parallax · Shorts · AI video)

Started Dec 14 after the owner's decision in `HANDBOOK.md` section 2 ("Dec 14"): AI video is allowed if it looks photoreal, is as accurate as the model allows, and is free. Job: find the free route and prove it with one 5-second test clip. Nothing more until the owner has seen it.

## Route (Dec 14)

- **GPU:** Kaggle notebooks, free T4 (about 30 GPU h/week, no card). Needs a free Kaggle account with a verified phone (this unlocks GPU and internet in notebooks). Driven from a chat through Kaggle's REST API; the owner's new-style API token (KGAT_…) sits in the environment's network secrets for `api.kaggle.com` (sent as `Authorization: Bearer`), never in the repo. The Kaggle username comes from the push reply and is never committed.
- **Model:** Wan 2.2 TI2V-5B (`Wan-AI/Wan2.2-TI2V-5B-Diffusers`), Apache 2.0, so commercial use of outputs is fine. Native 704×1280 (9:16), 24 fps; 121 frames = 5 s.
- **Rejected:** HunyuanVideo (licence excludes the EU/UK/South Korea), CogVideoX-5B (commercial use needs registration), LTX-Video (custom licence with a revenue cap), and hosted free tiers (no commercial licence on free plans, or a card is needed). Hugging Face *tokens* stay unused (Dec 9); the weights download anonymously.
- **Expected:** about 1 h of T4 per 5 s clip (estimate, not measured yet). Good on light, terrain and sky; weak on fine machinery and on true scale (e.g. Earth's ~1.9° from the Moon).

## Files

- `tools/shorts-ai/wan_clip.py`: the Kaggle script (prompt inside; fp16 with an NaN preflight that falls back to bf16). Writes `clip.mp4`, three PNG frames and `meta.json` to `/kaggle/working`.
- `tools/shorts-ai/kaggle_run.sh`: `push`, `status`, `fetch <dir>` against the Kaggle API. Talks to `api.kaggle.com/v1/kernels.KernelsApiService/*`.
- Clips stay out of git (scratch folder or artifacts).

## Log

- **Dec 14:** route picked and reported to the Manager. Credential form saved for `www.kaggle.com`, but every authenticated call returns 401 "Unauthenticated". Likely cause: the saved value is a new-style Kaggle "API token" (KGAT_…, bearer) instead of the legacy username + key from `kaggle.json`, or the username/key are swapped. Blocked until fixed.
- **Dec 14, ~10:40:** owner switched to a new API token (iPad, no kaggle.json). It works on `api.kaggle.com`, but `SaveKernel` replies "Your account is too new to run notebooks. Please try again later." Blocked by Kaggle's new-account hold. Phone verification may be part of it. Retry later; nothing else to do meanwhile.
- **Dec 14, 13:33–13:55:** Kaggle accepted the job. Run 1 failed on a GitHub install of diffusers (now installed from PyPI). Run 2 showed the real cause: the notebook has no internet (DNS fails), although the push asks for it. Kaggle gives internet only to phone-verified accounts, and the switch may also need turning on once in the notebook's settings. Waiting on the owner.
- **Dec 25:** owner set Internet On and GPU T4 in the notebook (v3, Dec 22). A new push today was accepted but made no new version; status calls return 429. The only log still shows no internet (DNS fails on pypi.org). Stopped, as the Manager asked; next step is the owner's "Save & Run All" on kaggle.com.
