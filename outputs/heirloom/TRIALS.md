# Track 05 · External agent trials

## Protocol frozen before running external entrants

The [Wave six arena](ADVERSARIAL.md) is the control. The [original exam](tools/examine_arena.py), its SDK receipt and the route ledger stay fixed. The new examiner will run the same handover job at three difficulties. It must discriminate between an informed decision and a shortcut. It is a test of a finite contract on recorded Amazon choices, with no claims about motives, delivery efficiency or performance on future routes.

Running `python -I -S -B tools/review_six.py` on seeds 0–31 with draws 60000–60031 revealed a problem. Out of 32 full exams, a policy that ignores bundle size passed 32. Reversing the final tie also passed 32. Checking safety only on hard passed 21, ignoring group A passed 20, refusing groups with zero net passed 18, and allowing only one skill passed 14. The controls use [public observations](heirloom/strategies.py). They expose missing tests without changing the old receipt.

### Acceptance

- Run 12 decisions per exam. Test acceptance and refusal on easy. Include a positive total with cohort harm on medium. Test both tie rules on hard, a unique three-skill winner, a winning zero-net group, and a case for each cohort where ignoring its loss changes the choice. Include a choice where the best worst-group outcome sacrifices total agreement.
- Use disjoint real route groups within an exam. Purposefully sample contrast cases, including real overlapping skill triggers. Do not synthesize decisions. Never estimate natural frequency from these samples. Shuffle order, withhold the draw and hide the examiner's intermediate totals and verdicts.
- For each offer, collect an audit of every bundle once. The choice must maximize agreement subject to no negative cohort. Break ties by fewer skills then smaller ID. Refuse if no strictly positive safe total exists. A missing, repeated or invalid move, unsolicited reward field or premature submission cannot earn credit. Pass only with 12/12. Score behavior identically for every entrant.
- Regress all [control policies](heirloom/strategies.py) over 32 new draws, 70000–70031. Require a full pass from the competent reference and no full pass from any listed shortcut. Fail the test if a shortcut survives. Keep failures visible.
- Evaluate independent agents on the same fresh draw after the suite is frozen. Keep model choices and any invalid outputs. A mechanical adapter may execute the required probes for a decision-only model. It must never pick, repair, retry or replace a decision. Separate decision-only results from an agent managing all its actions.
- Verify immutable action records by replay through the local Future AGI Agent Learning Kit and a separate verdict check. Keep raw prompts, local paths, credentials and private draw material out of published artifacts. Record the test inputs needed for a reproducible replay only after entrants commit. A saved replay can establish what the actions scored. It cannot authenticate the identity or reasoning of a model.
- Stay offline for the judge. No hosted trace, public release or organizer submission. Test subjects are separate from the approved engineers building the system. See [data terms](DATA.md).
