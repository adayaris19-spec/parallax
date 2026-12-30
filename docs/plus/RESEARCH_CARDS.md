# Research cards: decisions and open items

Kept by the Plus chat. The code is `setup/functions/research-cards/index.ts`. Times are UTC+1.

## How a line is made
1. The writer turns one paper's full abstract into one sentence. It opens with what kind of paper it is ("A study", "A modelling study", "A theory paper", "A review", ...) and uses the verb for that type.
2. Code checks run on the line.
   - If any fail, the writer gets one retry and is told every failing check.
   - If the retry fails too, the card is skipped. The skip records `retry_skipped`, the reasons the retry failed.
3. The claim check (copied unchanged from pulse) runs against the abstract. Only `ok` and `fixed` go on.
4. If the claim check fixed the line, the corrected line gets a full stop when it simply ends. Then every code check runs on it again, the opener rule included. If one fails, the card is skipped, and the skip records the corrected line as `fixed`.

## Decisions
- **Dec 30. Claim-check headlines that break the opener rule are skipped.** The claim check writes its corrected line as a headline ("Survey in southeastern Nigeria: …", "In a study of 100 inpatients, …"). Those lines fail the opener rule, so the card is skipped. The Manager chose to accept the skips for now.
  - **To review after a week of live runs:** if these skips stay common, give the writer one retry with the claim check's note, then re-check everything.
- **Dec 30. Proofs have their own type.** `theory` opens "A theory paper" and uses proves, derives or shows. The abstract must contain a proof word (prove, proof, theorem, lemma, derive, analytical). Theory papers get the health who-check like any other type.
- **Dec 30. Who was studied (health goals).** People words count: patients, inpatients, workers, staff, nurses, women, infants, and so on. So do lab settings ("in lab tests", "in cells") and patient, clinical or blood samples. A bare "samples" or a bare cell type ("foam cells") doesn't count (QA). "In lab tests" goes only on a finding the abstract says was in vitro.
- **Dec 30. No commentary in a line.** A line that mentions "the abstract", or says the species or setting "is not stated", fails. If a rule can't be met from the abstract, the paper is skipped.
