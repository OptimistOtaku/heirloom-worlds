# Wave 16 · The last shift

## Resume here

Read [the masterplan](../../masterplan.md) and the [timed script](SCRIPT.md). Watch the local cut in outputs/Heirloom-Worlds-The-Last-Shift.mp4 before changing the edit. The owner asked to keep the film out of Git. No posting, submission, cloud trace, or recruitment is authorized by this handoff.

**The status is a finished visual cut with dialogue bubbles and stereo sound effects.** It runs 150 seconds. The end includes 30 seconds of value and pilot positioning. The script was locked first at `284d341`. Character and town models and the private interview tool were saved at `207aebf`. Source for the completed cut is at `2bd2850`. The original score could not be saved after retrieval and recovery. The approved mix here contains no music or spoken voice. Do not treat the score as a file on disk. Do not retry an unavailable transfer or reconstruct it. If the owner provides a narration recording or licensed music file, edit it on a separate track and keep this first cut.

## Next decisions

1. Start the next work session with the operator test. Use [the human procedure](../HUMAN.md), in person or through an approved facilitator. No driver or dispatcher has answered personally. The owner consented but delegated all decisions. Never convert an AI choice to a human answer. Keep the untouched human session separate. Record only a role, goal and direct voluntary responses in local private storage. The next participant should predeclare the operational constraint before seeing cases.
2. Revisit the review gate with the owner. An all-six-worse veto still admits a mix of large losses and small gains. Consider a predeclared total-travel limit and worst-route tolerance. Ask the operator what trade-offs are acceptable and verify the new policy on fresh authorized routes. No prospective claim can be made on these already examined cases.
3. Rehearse the live app independently. The film uses actual app frames and animated explanatory scenes. It cannot replace a live run. Use [the submission checklist](../SUBMISSION.md) for the organizer-specific requirements. Dashboard proof, public-release approval, license review and prior-work disclosure are outstanding.

## Evidence

- The first AI study is summarized in [EXPERT.md](../EXPERT.md). The successor matched 5/6, yet estimated travel rose 46.4%. We introduced a veto after that failure. It worked on a replay.
- In a separate proxy session, the lead picked the stop with the lower sum of initial and shortest onward drive time. Eight examples led to a frozen prediction record before the six exam choices. The original matched 1/6 and the fresh planner 6/6. Three fixed and three deliberately challenging choices all matched. All six input-masking and reversal checks succeeded. The six simulated deltas summed to **3,121.2 extra seconds**, with three improvements and three regressions. The smallest delta was −398.7 s and the largest +2,040.4 s. The rule reached review. The aggregate outcome was unfavorable. No operational rollout, human validation, measured savings or generalization claim follows. This was a check on a specified preference, not a test with an independent respondent.
- The 96 tasks per Arena control represent historical practice results. The race is an illustration of these verdicts. The separate 12-round evaluation belongs to [Wave 15](../ARENA15.md). The sponsor numbers are reconciled in [BENCHMARK.md](../BENCHMARK.md) and [FUTURE_AGI.md](../FUTURE_AGI.md).
- Local evidence lives in work/codex-cleanup/w16-director/evidence outside Git. The two respondent types have separate roots under work. No human answers were supplied. Never ship these directories with the application.
- Local checks passed six session tests. The render used Chrome and Three.js for the product and the rigged cast, followed by an H.264 encoder and FFmpeg. All 3,600 frames decoded, no black interval of 0.8 seconds or frozen interval of one second was detected. The 1920 × 1080 file runs at 24 fps with 48 kHz stereo AAC. Original file SHA-256 is `648e28539916f55e0d835bdd93c72749bbc7e07a03684b776bed3f196358190e`.

## Rebuild locally

From outputs/heirloom, use a new empty private SHOTS directory. Supply an existing Chrome binary via CHROME_PATH if needed. Use Node with Playwright Core, Python with NumPy, a WebCodecs H.264 encoder and FFmpeg. Start the local server on port 8731 for the capture. Use the existing private trace report capture, never resend a trace.

```powershell
node film/capture.mjs
Copy-Item ../Handover-trace.png -Destination "$env:SHOTS/trace.png"
$env:WIDTH='960'
node film/render.mjs
$env:WIDTH='1920'
$env:CUT='master'
$env:RENDER='0,150'
node film/render.mjs
python -B film/foley.py "$env:SHOTS/ambience.wav"
ffmpeg -n -r 24 -i "$env:SHOTS/master0.h264" -i "$env:SHOTS/ambience.wav" -c:v copy -c:a aac -b:a 192k -movflags +faststart ../review.mp4
ffmpeg -xerror -i ../review.mp4 -vf "blackdetect=d=0.8:pix_th=0.05,freezedetect=n=-60dB:d=1.0" -af volumedetect -f null -
```

Confirm the teaching screenshot still depicts the 18-second, two-parcel and 35-second, eight-parcel options. The UI randomizes sides, so check the labels before reusing any screenshot. Preserve [Amazon attribution and usage limits](../DATA.md).
