# bear-mini-study

A small, re-runnable study of inherited supply-chain risk, made while preparing
for the OpenSSF BEAR mentorship project "Measuring Inherited Supply Chain Risk
Across Open Source Ecosystems".

**Question:** when a package depends on packages with weak OpenSSF Scorecard
results, do those weak dependencies actually carry more known security
advisories than well-scored ones?

It also gives small-scale answers to the three BEAR questions: which Scorecard
checks are low most often, how often well-scored roots depend on weak
packages, and whether many roots share the same weak packages.

## How it works

1. `roots.txt` lists the packages to start from.
2. `collect` asks the deps.dev v3 API for each root's resolved dependency tree,
   then for every package in it: its source repository, that repository's
   Scorecard result, and the advisories (OSV ids) affecting that version.
   Every answer is cached in `.cache/`, so a run can resume and be replayed.
3. `report` groups each dependency as weak, ok or unknown (no Scorecard) and
   prints Markdown tables. Unknown is always shown, never dropped.

## Run it

Needs Python 3.10+ and no other packages.

```
python -m bear_mini.cli collect roots.txt data/dataset.json
python -m bear_mini.cli report data/dataset.json --threshold 5 > RESULTS.md
python -m bear_mini.cli report data/dataset.json --threshold 4 > RESULTS_t4.md
```

Tests run offline against a fake API:

```
pip install pytest
python -m pytest -q
```

## Limitations to keep in mind

- deps.dev resolves one dependency tree per version; real installs vary with
  platform, Python version and optional extras.
- A package with more users may simply get more security research, and so
  more advisories. A higher advisory rate is not proof of worse practices.
- Some dependencies have no linked repository or no Scorecard; they are
  reported as unknown.
- The choice of threshold changes the answer; compare at least two.

## Findings

From one run on 10 PyPI roots, collected 2026-12-12. Full tables:
[threshold 5](RESULTS.md), [threshold 4](RESULTS_t4.md).

**Main question: this run cannot answer it.** None of the 64 unique dependency
versions had a known advisory: 0 of 8 weak, 0 of 44 ok, 0 of 12 unknown. With
no advisories in any group there is nothing to compare. This does not show
that weak dependencies are safe: 0 of 8 would still be unsurprising if the true
rate were as high as about 30%. A likely reason is that the study looks only at
the latest version of each root, whose dependencies mostly resolve to recent,
already patched releases.

**The three BEAR questions, at this small scale:**

1. *Which checks are low most often?* Among the dependencies' repositories,
   CII-Best-Practices scored below 5 in 49 of 52, Branch-Protection in 23 of 26
   and SAST in 38 of 52. Branch-Protection had a usable score for only half of
   the repositories.
2. *Do well-scored roots depend on weak packages?* At threshold 5, 2 of the 4
   roots scoring 7 or more do (pandas and scrapy). At threshold 4, none do: all
   8 weak packages score between 4.2 and 4.7, so this answer depends entirely
   on where the line is drawn.
3. *Do many roots share the same weak packages?* Not here. Each of the 8 weak
   packages appears under exactly one root.

**What limits these numbers:**

- scrapy alone brings in 47 of the 64 dependencies, so the totals mostly
  describe scrapy's tree.
- fastapi's "0 deps" is missing data, not a real zero. deps.dev had no
  dependency graph yet for 0.168.0, released the day before collection, so only
  9 roots contribute dependencies.
- httpx resolved to a pre-release (1.0.0.dev6), because that is the version
  deps.dev marks as default.
- The tables count advisories on dependencies only. scrapy itself is listed
  with one (PYSEC-2017-83).

**Next step:** repeat this with older, pinned root versions and more roots, so
that some dependencies do have advisories and the groups can be compared.
