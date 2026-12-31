# Private two-stage interview

This is a facilitator's guide. It records no participant outcomes. Use the
[Amazon data terms and attribution](DATA.md) for noncommercial research.
The questions come from simulated trips on real manifests. Travel values are
estimates and service values are plans. The interview tests agreement with a
respondent's decisions. It cannot establish motives, savings or job proficiency.

## Before asking

Obtain permission before recruiting anyone. Use a private terminal and keep
the session key with the facilitator. Explain that participation is voluntary,
answers can be skipped, and the participant can stop. Agree on retention and
who can inspect the local files. Ask for explicit consent to save the role,
goal, choices and results locally for this study. If declined, stop. Collect
no names, employer details or customer records.

Ask the participant to self-report their role and select a goal before seeing
the first pair. The available roles are `dispatcher`, `driver`, `other` and
`undisclosed`. Goals are `travel`, `throughput`, `zone` and `other`. This is
context only. The learner sees the choices and facts. A self-reported role
does not verify expertise or independence.

## Facilitator steps

Run from `outputs/heirloom` with Python 3.11 or newer. Replace `KEY` with the
private key printed by the first command. Enter replies at the prompts.

1. Run `python -B tools/human_session.py start`. Show only the question legend
   and eight numbered rows. Each row is a separate next-stop choice. Take
   A or B, E for either, or M for an essential missing fact. Stop teaching at
   M. The learner can also add drive and onward seconds.
2. Run `python -B tools/human_session.py teach KEY`. Enter `yes` only with
   consent, then the role, goal and letters in order. Preserve any refusal as
   the outcome. Do not revise replies to produce an exam.
3. If six questions appear, **save the full commitment privately before
   asking them**. Keep this witness separate from the session directory.
   Give the same participant only the legend and six numbered rows. Withhold
   the file contents, predictions and question types. Use
   `python -B tools/human_session.py show KEY` to recover the current panel.
4. Run `python -B tools/human_session.py exam KEY`. Enter the saved commitment
   and six letters. The command checks the frozen record, scores once and
   prints a private summary. No command authorizes a live handoff.

For **AI proxy simulations** add `--proxy` to every command, beginning with
`python -B tools/human_session.py --proxy start`. Use a separate session.
The teaching prompts take only a goal and choices. Proxy replies must never
enter human mode or count toward human validation.

## Evidence and limits

The [existing exam protocol](EXPERT.md) uses seven teaching routes, then
three fixed questions and three deliberate disagreements across three other
stations. It requires five firm teaching choices, a consistent rule and full
challenge coverage. A fresh interpreter evaluates the rule. The commitment
binds the teaching record, goal, predictions, randomized question order and
sides, masking and rollback controls. A retained witness detects edits. It
cannot prove who answered, when they answered or what files they inspected.
These manifests have been studied before. Only the new replies are prospective.

Compare original and successor matches out of firm answers separately for
fixed (`audit`) and targeted (`challenge`) questions. At least five firm
answers, no losses, gains at two stations and all six masking and rollback
checks are required. Missing information vetoes adoption. After a passing
score, six simulated travel differences are reported in seconds. Positive
means longer. All six longer blocks transfer even if the score passed.
The final `stage` and `reason` include this veto. No other goal is measured.

Records are unencrypted JSON in Git-ignored `work/human-sessions` and
`work/proxy-sessions` at the repository root. Keep keys, commitments, panels,
answers and results private. No automatic expiry or upload occurs. Honor
withdrawal and the agreed deletion date for the specific folder and witness.
The tests use disposable software controls only.

```sh
python -B -m unittest discover -s tests -p test_human_session.py -v
```
