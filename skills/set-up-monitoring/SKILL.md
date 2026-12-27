---
name: set-up-monitoring
description: Watch a production or delivery metric with fixed thresholds, so an unusual change is logged, diagnosed or turned into an intent automatically.
disable-model-invocation: true
---

# Set up monitoring

Goal: production problems come back into the workflow as an `intent.md`, without waiting for someone to notice.

A plain script decides **whether** something is wrong. Claude only helps explain **why**.

**Before starting:** a metrics source to query, the PR gate, and a rehearsed rollback. This doesn't replace normal alerts. Uptime and error alerts that wake a person come first.

## Steps

1. **Pick one metric** with a stable normal level: error rate after deploy, CI failure rate, or PR cycle time. Add more only when the first is useful.
2. **Copy the detector.** [assets/detect.py](assets/detect.py) and [assets/test_detect.py](assets/test_detect.py) go in `scripts/monitoring/`. It compares new readings with the average and spread of the baseline, and also catches slow drift. Run its tests.
3. **Set the tiers** in [assets/bands.yaml](assets/bands.yaml), kept in Git:

   | Distance from normal | Response |
   |---|---|
   | 1 sigma | Log it |
   | 2 sigma, or slow drift | Claude diagnoses, read-only |
   | 3 sigma | Claude drafts an `intent.md` as a PR, or runs a rollback runbook approved in advance |

4. **Provide the readings.** Write `scripts/monitoring/fetch.sh` to print `timestamp,value` lines, hourly and oldest first, from your metrics store using a read-only token.
5. **Test it on history** before turning it on. Feed it the last 60 days. It should catch known incidents and stay quiet otherwise. Tune the bands, not the code.
6. **Schedule it** with [assets/monitor.yml](assets/monitor.yml), or call the same script from your monitoring webhook. The job that runs Claude has no write access. A separate job opens the PR.
7. **Name who triages.** Each finding is fixed now, scheduled, or dismissed with a reason. Use dismissals to tune the bands.
8. **Close the loop.** After the fix ships, add an eval with `/set-up-evals`.

Automatic rollback is a separate, explicit decision by the release approver. Start without it.

Teams on Slack can also bring Claude into the incident channel with Claude Tag. `/diagnose-incident` covers the investigation and the lessons file either way.
