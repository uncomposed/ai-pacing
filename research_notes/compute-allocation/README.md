# Compute allocation disclosure (VCAD) from the AI-pacing side

Research note for proposed nodes I109, H109 and Q109
([issue #109](https://github.com/uncomposed/ai-pacing/issues/109)). This is research,
not specification. It can motivate a proposal; it does not change `spec/ai-pacing.yaml`.

**Sources.** Romeo Dean and Thomas Larsen, *Pacing AI via Compute Reallocation*,
<https://pacing-ai.com/home>, 2026-11-17, with Supplements A to D (Supplement C by Alek
Westover and Nathan Sheffield) and the appendices. The page text was read in full on
2026-11-18. Also Eli Lifland, *Verified Compute Allocation Disclosures as a
Foundational Governance Tool*, AI Futures Project blog, 2026-11-10.

**Evidence status.** `allocation_model.py` has two parts:

- **Section 1 replicates the report's arithmetic.** It recomputes the report's
  aggregate error estimates and its chip-aggregation example from the report's own
  inputs. This shows the arithmetic is right. It does not test the inputs, which are
  the authors' expert judgments.
- **Sections 2 to 4 are arithmetic on assumed inputs.** They are checked against closed
  forms in `test_allocation_model.py`.

Nothing here is empirically validated. The report's error shares are estimates of
capabilities-equivalent compute, not measurements or calibrated probabilities.

```sh
python3 research_notes/compute-allocation/allocation_model.py            # print the tables
python3 research_notes/compute-allocation/allocation_model.py --check    # compare with results/scenarios.json
python3 research_notes/compute-allocation/test_allocation_model.py       # run by make check
```

## 1. What the report proposes

**The claim.** Superhuman AI researchers are likely before the end of 2027 and likely
misaligned. Technical safety measures are not enough without a significant slowdown,
and US labs leak algorithmic progress to China. So US labs should slow down
unilaterally now, and broaden the regime over time. The report calls Verified Compute
Allocation Disclosures (VCAD) "crucial for nearly all pacing proposals less extreme than
shutting off the GPUs".

**Baseline methodology.** It can be implemented today, but is not robust to a lab that
lies.

1. **Log.** A database lists every workload's GPU-hours with metadata: type, owner or
   API key, GPU type, time window, model, data, token counts, transcript unless
   zero-data-retention (ZDR), whether it feeds training, and pointers between agents
   and the jobs they launch.
2. **Classify and aggregate.** Hours from different chips are converted into
   H100-equivalents using the lab's own willingness-to-pay ratios, which are
   published. Each workload is classified as capabilities or not, by AI with manual
   human review. "Capabilities" means any positive capabilities effect, and is the
   default. Idle compute is estimated separately: hot spares, downtime, new racks.
3. **Disclose,** for example every two weeks:
   - the overall allocation, the methodology and error estimates;
   - the chip-conversion ratios;
   - summaries of about 30 randomly sampled non-capabilities projects.

   The disclosure starts as part of the company's SB 53 framework. It should move as
   soon as possible to a channel with liability, such as financial disclosures or
   regulation.
4. **Verify.** A third-party auditor checks four things:
   - **Completeness:** total GPU-hours against contracts and datacenter capacity.
   - **Integrity:** spot checks of workloads against expected compute, and a review of
     the logging code.
   - **Classification:** an independent classifier plus manual review.
   - **Signs of goodharting:** subsidized inference contracts with large companies,
     and non-capabilities projects that absorb large amounts of compute.

   Auditors also interview researchers privately.

**Worked example.**

| | Serving customers | Safeguard classifiers | Capabilities R&D | Non-capabilities R&D | Idle |
|---|---|---|---|---|---|
| Today | 19% | 4% | 64% | 4% | 7% |
| Assumed under a 20% cap | 65% inference | (in inference) | 20% | 15% safety and other uncapped uses | |

About 2% of the "today" serving share is traffic the lab trains on, which counts as
capabilities. Their analysis assumes the capped allocation, though the report says
the cap could be set lower.

**Seven attack classes and their error estimates** (Supplement A), in points of total
compute that would help capabilities as much as the attack does.

**Scenario 1 (plausibly deniable)** means the lab breaks the spirit of the rules, but
does not lie to auditors. A small group (1–3) of rogue employees may go further.
**Scenario 2 (leadership-backed conspiracy)** means leadership lies to auditors and has
employees tamper with logs, with at most about 30 people involved.

| Attack | Baseline S1 | Baseline S2 | Robust S1 | Robust S2 |
|---|---|---|---|---|
| 1 Hidden off-books compute | 1 | 10 | 1 | 1 |
| 2 Fake idle compute | 3 | 8 | <0.1 | 1 |
| 3 Hidden efficiency (overreported uncapped workloads) | 2 | 18 | 1 | 2 |
| 4 Launder internal inference as external | 0.2 | 2 | <0.1 | <0.1 |
| 5a External AI R&D via third parties | 5 | 45 | 1 | 2 |
| 5b External data generation via third parties | 2 | 6 | <0.1 | <0.1 |
| 6 Train on normal external inference | 0.2 | 5 | <0.1 | <0.1 |
| 7 Exploit the capabilities classification | 2 | 20 | 0.5 | 5 |
| Aggregate, p=2 norm (top-2) | 7 (8) | 55 (65) | 2 (2) | 6 (7) |

**Robust auditing** (Supplement B) adds 17 measures:

- red-teaming the classifier;
- publishing descriptions of safety research;
- data and code provenance, counting bought research and data against the cap;
- know-your-customer (KYC) checks;
- a cap on ZDR traffic, and audits of large ZDR users;
- broader financial auditing;
- a chip registry;
- power sensors installed by auditors;
- logging run by auditors;
- auditor-run benchmarks and replays on the live stack;
- low-level logging of kernels and computation graphs;
- random memory spot checks;
- inference verification, for example with zero-knowledge proofs;
- proof of learning;
- bug bounties and whistleblower programs;
- cycling researchers between teams, and forced vacations.

The headline is that undetected excess could be held to about 5 points "assuming
high-taste auditors AND either broad industry adoption or high-cost policies", under
significant adversarial pressure but not large-scale fraud.

**What counts as capabilities** (Supplement C). Everything is capabilities except:

- idle compute;
- narrow product development;
- serving customers, unless the lab trains on customer traffic, outsources
  capabilities work to customers, or customers themselves do central capabilities
  work;
- a short list of narrow safety activities: alignment evaluations,
  internal security work, whitelisted research areas (interpretability,
  chain-of-thought informativeness, model persona, model organisms without new
  algorithms, theory), running monitors, running misuse classifiers, and incident
  investigation.

Whitelisted research must be published at its start and at its end. Capabilities
evaluations, dangerous-capability evaluations, control evaluations, training monitors
and classifiers, RLAIF and scalable oversight all count as capabilities. A monitor
that is iterated against becomes a reward model, and so counts as capabilities.

**Deployment lags** (Supplement D) come in three variants:

- **Uniform lag:** no use of a new model at all for N months. This is easier to verify
  than compute reallocation.
- **Internal lag:** no internal use. This reintroduces attacks 4–6, and must cover
  other labs' models.
- **Internal lag with a safety carve-out:** this also reintroduces attack 7.

A new attack 8 also applies: using a model internally while it is still "in training".
The report estimates it at about 2–4 points if training runs are capped at 10% of
compute.

**Appendices.**

- **Chip aggregation:** the worked example gives 596M H100e-hours.
- **ZDR:** about 30% of inference. External ZDR is classified by API key with KYC.
  Internal ZDR is counted as capabilities.
- **Scoping to OpenAI and Anthropic:** the Microsoft IP-sharing problem, data vendors,
  and a rule that customers using more than 1% of a lab's compute must either not do
  AI R&D, run VCAD themselves, or be counted against the cap.

The blog post adds that a cap avoids a software overhang but not a compute overhang. If
a cap is relaxed quickly, the diverted compute returns to research at once.

## 2. Replication

`allocation_model.py` section 1 recomputes every aggregate in the report's four error
tables from the per-attack cells. Every one matches to the report's whole-point
rounding. The largest difference is the baseline scenario-1 sum, which computes to 15.4
and is printed as 15. Robust-table cells printed as "<0.1" are entered as 0.1, an upper
bound.

The chip-aggregation appendix also reproduces: 595.9M H100e-hours, split 63.9 / 1.9 /
19.1 / 4.0 / 4.0 / 7.0 per cent. So do the attack 5a formulas: (40% + 5%)/9 = 5%, and
under robust auditing (20% + 5%)/9 = 2.8% and (20% + 5%)/3 = 8.3% before the financial
auditing step.

What the replication does not check:

- the per-attack estimates;
- the usefulness penalties applied to diverted compute (2x, 3x, 9x, 20x), which drive
  several cells;
- the choice of a p=2 norm or top-2 as the aggregation rule.

The report justifies that choice by limits on conspiracy size and conflicts between
attacks. Perfect stacking would give 15 and 114 points under baseline auditing.

## 3. Mapping onto the kernel

**Agreements.**

| AI pacing | VCAD |
|---|---|
| K5: start domestically, stay extensible | Start with US frontier labs unilaterally, broaden iteratively, international regime later |
| I11: hold audit signals out of training | "Companies must not iterate directly against monitoring, or else the monitoring is considered a capabilities activity" |
| I12: router, with a measurement half-width that sets the smallest enforceable margin | Audit error sets how tight a cap can be (section 4 below) |
| Q17: only independently developed models should count | Microsoft's licence to OpenAI's IP; laundering research through data vendors and partners |
| I4: observable uncommissioned reserve | "Idle" counts as non-capabilities, and power sensors verify it |
| H93: internal use paced by audit coverage | Internal deployment lag with a safety carve-out |
| D2: rival laboratories as the attack surface | Third-party auditors with "high taste" |

**Tensions.**

1. **K2 and the destination of reallocated compute.** VCAD slows research by moving
   compute into serving: 65% inference under the worked cap, against 19% today. K2
   paces the conversion of capability into economic and other power. Serving at three
   times the volume is exactly that conversion, at the current frontier, and it deepens
   the civilian entanglement D4 tracks. K4 does not catch it, because the served models
   are at or below the frontier.

   The two are not contradictory: VCAD slows the frontier's advance, and K4 and D1 gate
   releases above it. But "where should non-capabilities compute go" is a real policy
   choice the report does not make. An observable reserve (I4) would slow both. Q109
   asks this.
2. **K3 and what is paced.** K3 lets bounded research run under a different regime, and
   K2 explicitly does not aim to freeze intelligence. VCAD paces research directly.
   There are two readings:
   - internal research use of an unreleased model is "bounded research", so VCAD sits
     outside the kernel and needs its own justification;
   - internal AI R&D use is itself consequential use, because the recursive-improvement
     loop is how capability turns into power. Then K4 already requires an adversarial
     case for it above the public frontier, and VCAD is an input-side sensor for that
     rule.

   Q109 asks which. The second reading fits the report's own case for urgency.
3. **K6 and the reference.** VCAD's cap is a fixed share. It does not respond to foreign
   capability, and relies on the US lead (analysis "forthcoming"). K6 would index the
   permitted level to a reference such as the non-signatory frontier (I12 and Q17), so
   that foreign restraint is reciprocated and foreign racing releases the brake
   automatically.

   A share cap has its own ratchet: permitted capabilities compute grows with total
   compute. The report considers buying compute providers a slow, transparent loophole
   it is not worried about.
4. **`docs/bootstrap-pacing.md` §5, "design for opacity".** The baseline methodology
   trusts the lab's own logs. Robust auditing moves toward measurements outside the lab's
   control: power sensors, auditor-run logging, a chip registry, inference verification.
   I109's ledgers move further in that direction for inference.

**D2 as a contribution back.** Hidden efficiency is the largest attack under Scenario 2
apart from third-party R&D and classifier exploits. It hinges on how many GPU-hours a
workload really needs. Rival laboratories know serving efficiency better than any
auditor. Letting qualified rivals attack the disclosure's efficiency figures under
confidentiality, as D2 lets them attack safety cases, targets that attack directly.

## 4. How tight can the cap be?

Undetected excess is measured in points of total compute, so its size relative to the
cap grows as the cap tightens (section 2 of the model):

| Audit error | Cap 30% | Cap 20% | Cap 10% | Cap 5% | Smallest cap within 1.25x |
|---|---|---|---|---|---|
| Robust, S1 (2 points) | 7% | 10% | 20% | 40% | 8% |
| Robust, S2 (6 points) | 20% | 30% | 60% | 120% | 24% |
| Baseline, S1 (7 points) | 23% | 35% | 70% | 140% | 28% |

If the cap is meant to bind a lab willing to conspire, the report's own robust figure
supports a cap no lower than about a quarter of compute. That is above its own 20%
example. Tightening the cap ("it may become important to dial the compute cap down more
aggressively") needs the error to fall in proportion.

This is the same structure as I12, where the router's half-width sets the smallest
enforceable release margin. Every repo mechanism has this shape: pace a quantity against
a reference, with sensors of known error σ, and the tightest enforceable margin is about
σ.

With total compute doubling every year (an assumption), a 20% share cap permits 0.2,
0.4, 0.8 and 1.6 times year-0 total compute over three years. An absolute cap stays at
0.2. A share cap ties the pace of research to commercial scale.

## 5. Can you back out the compute a response used?

The router knows which model served a request, and with inference verification it can
know this cryptographically. It also knows the token counts, so it can compute the
FLOPs. GPU-hours are FLOPs divided by peak FLOP/s times utilization, and utilization
(batching, parallelism, speculative decoding) is the lab's private number. That is the
whole of attack 3: the report thinks a 5–10 person inference team could hide a 20–30%
efficiency swing.

Section 3 of the model bounds the capabilities share as the residual: total, minus
serving inferred from routed FLOPs, minus other verified uses. The true capabilities
share is 20%, serving is 65%, and utilization is known only to a stated relative
half-width:

| Utilization known to | Capabilities share bounded within | Width |
|---|---|---|
| ±25% | −1.7% to 33.0% | 34.7 points |
| ±10% | 12.8% to 25.9% | 13.1 points |
| ±5% | 16.6% to 23.1% | 6.5 points |
| ±2% | 18.7% to 21.3% | 2.6 points |

A ±2-point residual needs utilization known to about ±3%. Uncertainty in the total adds
on top: a total known to 2% or 5% adds 2 or 5 points of standard deviation, because the
parts are measured in absolute hours.

So **a router alone does not beat robust auditing.** The residual is a completeness
check. Its value is that the lab cannot hide compute from it without the parts failing
to add up. It becomes a tight bound only once auditor benchmarks, replays and rival
review pin serving efficiency to a few per cent.

Taking the conservative direction, assuming maximum plausible efficiency, does not
rescue it either. An honest lab running at the low end of the range would then appear
to exceed the cap by the full width of the interval.

## 6. Two ledgers, kept private

The editor's design, with what each part needs.

**The external ledger** is a router through which all served inference passes, as I12
already proposes. **The internal ledger** is a second, auditor-held router for every
internal inference call. Each records, per request:

- the committed weight hash of the serving model;
- input and output token counts;
- the key class (external customer under KYC, internal user, team);
- the ZDR flag;
- a classifier verdict (AI R&D or not).

It retains no content. The classifier runs on content in transit, inside an enclave
the auditor attests, and only the verdict leaves.

**Publication.** Per-period aggregates are published with a commitment, such as a
Merkle root over the per-request records. Auditors open a random sample of records
privately. Noise can be added to small aggregates so that no customer can be
identified.

**Knowing which model answered.** Inference verification answers the question "how can
you be certain a prompt went to one of the models": registered weight hashes, plus
auditor spot recomputation or zero-knowledge proofs on sampled requests. The report
lists this as measure 14 and cites Anthropic's work on provable inference. It also
closes a channel the report worries about: hidden experiments on inference servers
cannot get their results out as "inference".

**What the internal ledger buys.** Auditing internal use becomes a completeness check:
does the lab send every internal call through the ledger? Unrouted internal compute
shows up in the residual and counts against the lab by default. The report already does
the same for internal ZDR.

What the internal ledger does not cover is training steps and experiments that are not
inference. Its coverage grows as AI R&D becomes agent inference (section 4 of the
model, with 30% of inference assumed to be rollouts inside registered training jobs):

| Inference share of capabilities compute | Routable share of capabilities compute | Share of total compute |
|---|---|---|
| 5% | 3.5% | 0.7% |
| 25% | 17.5% | 3.5% |
| 50% | 35% | 7% |
| 75% | 52.5% | 10.5% |

The internal ledger matters most in the regime the report is worried about: automated
AI R&D.

**The comparative prompts I12 needs** can run on the external ledger's traffic, under
I12's existing exclusions: flagged prompts are not copied, and raw prompt–answer pairs
are not sold.

## 7. Released models only, and evaluation counted as R&D (H109)

The stricter rule is that internal work may run only on publicly released weights. The
report's internal deployment lag is close to this, with the lag ending at public release
rather than after a fixed N months.

The audit difficulty is real: from the workload alone, you cannot tell "using the
unreleased model to help with research" from "evaluating the unreleased model". The
editor's answer is to stop trying. Every use of unreleased weights, evaluation
included, counts as capabilities compute. The only permitted uses are registered
training and evaluation jobs, and their outputs reach the research codebase only through
audited code and data provenance (measure 3). The audit then reduces to metadata:

- Was every internal call served from a released hash? The internal ledger checks this.
- Was every use of unreleased weights inside a registered job? Job records and the
  residual check this.
- Can the code and data in research jobs be traced to logged sources? Provenance
  checks this.

Supplement C already goes most of the way. Capabilities, dangerous-capability and
control evaluations count as capabilities. Alignment evaluations are exempt unless they
demonstrate AI R&D ability. The report's fallback, if alignment and capabilities
evaluations prove hard to distinguish, is to allow them only monthly or only through a
third party. H109 drops the exemption.

What remains, and what H109 is falsifiable on:

- **Leakage from evaluation into research.** Evaluations built from real, unsolved
  research problems are internal deployment under another name. This is attack 8's
  analogue. The report's mitigations are a frozen, registered set of evaluation tasks;
  an information boundary around training and evaluation; and caps on training and
  evaluation compute. It estimates about 2–4 points of leakage at a 10% training cap.
- **Cross-lab use.** The rule must cover other labs' unreleased models (Supplement D).
- **Private fine-tunes of released weights** are new weights. A definition must say
  whether they count as released.
- **Attacks 4–6 return,** because a more capable released model is available
  externally.

H109 claims that this metadata audit is at least as tight as classifying the same work
by content. It is withdrawn if a pilot shows otherwise.

## 8. Open problems for a pilot

- **Serving efficiency.** It decides whether the residual is useful. Benchmarks and
  replays by auditors and rivals are the candidate instruments.
- **Usefulness penalties.** These are the factors by which diverted compute is assumed
  less useful (3x, 9x, 20x). They dominate several estimates and have no empirical
  basis yet.
- **Aggregation.** Whether attacks really fail to stack, which is the case for the p=2
  norm, depends on conspiracy-size limits that are themselves guesses.
- **Where the non-capabilities share goes.** Serving or reserve (Q109).
- **The reference.** A share cap, an absolute cap, or a cap indexed to the foreign
  frontier or to audit coverage (Q109, K6, H93).
