# govdomains

[![CI](https://github.com/themains/govdomains/actions/workflows/ci.yml/badge.svg)](https://github.com/themains/govdomains/actions/workflows/ci.yml)

[![Docs](https://github.com/themains/govdomains/actions/workflows/docs.yml/badge.svg)](https://themains.github.io/govdomains/)

<!-- SPHINX-START -->

`govdomains` helps you build a list of likely government hostnames and inspect
why each one was included. It combines hostname patterns such as `.gov` with
evidence from source lists. It ships CISA, Govdirectory and UScityURL lists and can
collect more hosts from live sources or Common Crawl.

The affiliation classifier works on hostnames, including subdomains. The package keeps `agency.gov`
and `www.agency.gov` separate. It accepts URLs as input, but classifies the
hostname and reports when it ignores a path.

The 170 patterns, covering 162 country labels, come from
[gov_privacy](https://github.com/themains/gov_privacy). Neither the patterns nor
the lists establish a complete population of government hosts. A positive result
is an inference about affiliation; it does not verify ownership, existence, or
current use. A missing match means `unknown`.

## Install

Python 3.14 or newer. Until a PyPI release is published:

```sh
pip install 'govdomains[data] @ git+https://github.com/themains/govdomains.git'
```

The `data` extra installs PyArrow to read the bundled Parquet tables. Omit it
when using only patterns, local CSV imports, and network collection. Import and
classification work offline; fetching lists and querying Common Crawl require
explicit calls. You do not need a model, browser, paid API, or separate dataset
download.

## Discover candidates from outbound links

A county directory might link to its health department, its web designer
and a social media profile. Use the surrounding words to decide which
destinations to investigate. Install the `collect` extra for HTML parsing.

```python
from govdomains import Classifier, extract_outbound_links

links = extract_outbound_links(
    '<p>Health Department: <a href="https://clinic.example.org/">Services</a></p>',
    source_url="https://county.gov/directory",
    observed_on="2026-12-01",
)
classifier = Classifier()
for link in links:
    if classifier.classify_one(link.hostname, match_www=True).label == "unknown":
        print(link.hostname, link.scope, link.context)
# clinic.example.org root Health Department: Services
```

Pass HTML bytes or text and the original page URL after redirects. For archived
pages, use the original response body and capture date. The extractor works
offline and returns one record per link in document order, including repeats.
Use `Classifier(load_bundled().evidence)` to check source lists as well.

Links within one registrable domain are skipped. The packaged suffix list
recognizes private hosting boundaries such as separate tenants on GitHub Pages.
Unknown suffixes, invalid addresses and non-web links are skipped. A non-root
path, query or fragment gives `page` scope. Even a `root` link only suggests a
candidate. Check the destination before adding evidence. When counting referrals,
count distinct sources and inspect shared services and vendor credits.

## Score a captured page with piedomains

A domain can host different material over time. A city can also publish
services on a `.org` that no rule recognizes. Keep two observations for each
capture. What evidence ties the hostname to government? What did the page
serve when you collected it?

The optional `content` extra installs [piedomains](https://pypi.org/project/piedomains/)
and its machine learning dependencies. The models ship with piedomains
and run offline. Hostname classification works without this extra.

```sh
pip install 'govdomains[data,content] @ git+https://github.com/themains/govdomains.git'
```

```python
from pathlib import Path
from govdomains import Classifier, load_bundled, score_content

classifier = Classifier(load_bundled().evidence)
host = classifier.classify_one("www.sdcda.org")
page = score_content(Path("homepage.html").read_bytes(), model="us")
print(host.label, None if page is None else page["flag"])
```

For the December 31, 2026 capture of the San Diego County District Attorney
homepage, this returned `unknown True`. The hostname and default lists gave
no match. The page text gave us a reason to look at the site.

Use the hostname that served the saved page. Preserve the requested hostname
separately when a redirect changes it. Pass original HTML bytes or extracted
text as a string. For Common Crawl and other archives, remove archive navigation
and keep the capture date. Compare with dated hostname evidence from the same
period where possible. Today's registration cannot establish past ownership.

| Hostname evidence | Page flag | What to review |
|---|---|---|
| Unknown | True | A possible public service outside familiar namespaces. Verify the institution before adding the host. |
| Unknown | False | Neither method identified a candidate. A public service can still be missed. |
| Government | False | An unusual page, unrelated material or a model miss. Check the capture and redirects. |
| Government | True | The page resembles government sites. A placeholder or a page with unrelated ads can also score highly. |
| Any | No result (`None`) | The model lacked usable text. Keep the host in the inventory. |

Short pages can return `None`. For example, the US profile requires at least
50 words after address filtering. A failed fetch is a separate collection
outcome. Record it before calling the scorer.

The US profile is the default. Use `model="international"` for the multilingual
profile. A flag means the margin reached that profile's threshold. The margin
is not a probability. Scores never change hostname labels or establish
ownership, authenticity, expiration or compromise.

The [models](https://huggingface.co/gojiberries/piedomains-government)
learned from [directory labels](https://huggingface.co/datasets/gojiberries/piedomains-government-labels).
Some listings describe a different organization from the one shown in the
capture. Evaluation measures agreement with those lists. Historical pages
and interior pages have no separate benchmark.

## Use the bundled lists offline

```python
from govdomains import Classifier, bundled_sources, load_bundled

print(bundled_sources().keys())
snapshot = load_bundled()
print(len(snapshot.hostnames))
classifier = Classifier(snapshot.evidence)
result = classifier.classify_one("www.bundeskanzleramt.gv.at")
print(result.label, result.methods)
```

`load_bundled()` loads the CISA and Govdirectory snapshots shipped with the
installed package. It does not fetch updates. Pass `snapshot.evidence` to
`Classifier` to use the lists alongside the patterns; `Classifier()` alone
uses only patterns.

| Bundle | Unique listed hostnames | Observation date | Default |
|---|---:|---|---|
| `cisa` | 17,025 | 2026-11-06 UTC retrieval | Yes |
| `govdirectory` | 12,792 | 2026-11-06 UTC collection | Yes |
| `cisa_research` | 12,047 | Unknown, retained from gov_privacy | No |
| `govdirectory_research` | 9,695 | Unknown, retained from gov_privacy | No |
| `uscityurl` | 13,633 | September 2022, corrected through February 2025 | No |

Use `load_bundled("uscityurl")` for the municipal list alone or
`load_bundled("cisa", "govdirectory", "uscityurl")` to combine it with the defaults.
The authors report only the collection month. Dated queries exclude these
observations. An old address may have changed operators.

[UScityURL](https://github.com/caimeng2/UScityURL) by Meng Cai, Huiqing Huang
and Travis Decaminada ([2023](https://doi.org/10.1177/23998083231190961))
is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
We omit blank URLs, normalize hostnames and distinguish pages from whole
hosts. Keep this credit and note your changes when redistributing the data.

The Govdirectory snapshot covers its 46 published jurisdiction pages, including
the European Union. Those pages can omit government bodies. The package retains
website addresses, institution names, source categories, entity links, and
update dates where supplied. It preserves each source's categories without
mapping them to a common set of government tiers.

```sh
govdomains bundled
govdomains bundled --output lists.json
govdomains bundled govdirectory_research --output research.json
govdomains classify www.bundeskanzleramt.gv.at --bundled govdirectory
govdomains export lists.json --label government --output hosts.csv
```

Select specific snapshots with `load_bundled("govdirectory")` or
`load_bundled("cisa_research", "govdirectory_research")`. The older research
extracts are available only by name. Their observation dates are unknown, so
they cannot support a dated historical inference. For dated snapshots, the
retrieval date records when the list was collected; entries may already have
been stale.

`snapshot.hostnames` contains all listed candidate hosts. Some entries refer
only to a page on a host, so the number of candidates can exceed the number
classified as government. Use `export --label government` to select hosts
with evidence that supports that inference.

The four normalized tables occupy about 1.9 MB before wheel compression.
The repository keeps the raw downloaded responses in `data/raw/`, outside the
wheel. The [data documentation](https://themains.github.io/govdomains/data.html)
describes source coverage, historical comparisons, and how to fetch and rebuild
the tables.

## Classify hostnames

```python
from govdomains import Classifier, Evidence

classifier = Classifier(
    [Evidence("city.example", source="my-reviewed-list", observed_on="2024-07-01")]
)
for result in classifier.classify(
    [
        "agency.gov",
        "city.example",
        "agency.gov.example.org",
    ]
):
    print(result.hostname, result.label, result.methods)
```

The labels are `government`, `not_government`, and `unknown`. The default rules
identify likely government hosts and return `unknown` for the rest. Conflicting
positive and negative evidence produces `unknown` with
`reason="conflicting_evidence"`. Absence from a list never produces a negative.
Each result includes its matched rules and supporting source records, with
dates and original source categories. Results do not include probabilities or
inferred administrative levels.

```sh
govdomains classify agency.gov agency.gov.example.org
govdomains classify --file hosts.txt --snapshot sources.json
govdomains rules --country 'India'
```

Evidence applies at the scope recorded by its source. A listing for one page
on a commercial platform cannot establish that the whole platform is
governmental. List imports infer page scope from a non-root path, query, or
fragment. When constructing `Evidence` yourself, pass the hostname and set
`scope="page"` for a page listing. The default `scope="exact"` applies to the
whole host even if you pass a URL. Exact evidence does not extend to the
host's parent, siblings, or subdomains.

### Optional www matching

Use `classifier.classify_one("www.aacounty.org", match_www=True)` or
`govdomains classify www.aacounty.org --snapshot gsa.json --match-www`.
If the input has no decision or conflict, a positive exact list entry for
`aacounty.org` can supply the label. The result keeps `www.aacounty.org`,
reports `reason="www_variant"`, and shows the original listed hostname in
`evidence`. Negative exact evidence on the alternate host blocks this inference.

This works in either direction between a registered domain and its `www`
host. The boundary comes from tldextract's offline Public Suffix List,
including private suffixes. Other subdomains and page listings stay separate.
The two sites can have different operators. Leave the option off when you
need direct evidence for each host.

## Collect and combine sources

```sh
govdomains fetch cisa --output cisa.json
govdomains fetch gsa --output gsa.json

govdomains discover --suffix gov --index CC-MAIN-2024-30 \
  --max-pages 1 --checkpoint cc-progress.json --output cc-sample.json

govdomains merge cisa.json gsa.json cc-sample.json --output sources.json
govdomains export sources.json --label government --output hosts.csv
```

`fetch` retrieves the CISA `.gov` or GSA nonstandard-domain list available at
the time of the request. It records the retrieval date, content hash, and import
counts. The two lists cover different kinds of domains and can contain stale
entries or omissions.

`discover` searches one Common Crawl index for a suffix. It reads one page by
default. Use `--all-pages` to read every reported page; large namespaces may take
substantial time. The collector delays requests, sends them one at a time, and
retries transient HTTP failures.

A checkpoint records completed pages. Rerunning the same query resumes from the
last completed page. `--max-pages` sets the total page budget, including pages
already checkpointed. Use a separate checkpoint for each query. If the index
reports a different page count, collection stops and leaves the checkpoint
intact. Restart with a new checkpoint path to read the index from the beginning.

The collector reads URL records and saves one summary per host, with its first
and last capture timestamps. It does not save the URLs or page bodies. If
collection fails, it raises an error and preserves any existing final output.
`query_complete` records whether every reported page was read; a completed query
can still miss government hosts. Common Crawl observations have an `unknown`
affiliation label unless other evidence or rules support a classification.

```python
from govdomains.crawl import CommonCrawl, patterns_for
from govdomains import Snapshot
from govdomains.sources import fetch_list

with CommonCrawl("CC-MAIN-2024-30") as crawl:
    observed = crawl.collect("gov", max_pages=1)

combined = Snapshot.merge(fetch_list("cisa"), observed)
combined.save("sources.json")
combined.export_csv("hosts.csv", label="government")
print(patterns_for("United States"))
```

`patterns_for` exposes the notebook's country labels and discovery suffixes.
It does not promise coverage of all government namespaces in that country.

## Import local and historical lists

```sh
govdomains import-list old-cisa.csv --format cisa --source cisa-2024 \
  --date 2024-07-01 --output old-cisa.json

govdomains import-list uk.csv --column 'Domain Name' --source uk-list \
  --date 2025-01-13 --output uk.json

govdomains import-list combined_tsv_data.tsv --format govdirectory \
  --source govdirectory-extract --output govdirectory.json
```

The importer supports `cisa`, `gsa`, `india`, `govdirectory`, and `generic`
formats. Generic CSV expects a `hostname` column; use `--column` and
`--delimiter` for other tables. The importer preserves selected institutional
attributes, counts missing and invalid values, and rejects incompatible schemas.
Both list and crawl imports reject duplicate column names.
It treats URLs with a path beyond the root as evidence about that page, which
alone cannot label the host government. Files without a supplied observation
date stay undated; filenames and Git history do not determine that date.

To reuse a notebook-exported Common Crawl CSV without retaining URL rows:

```sh
govdomains import-crawl common_crawl_sample_n1000.csv \
  --source CC-MAIN-2024-30-sample --output crawl.json
```

The crawl importer reads the `url` and `timestamp` columns, groups observations
by hostname, and preserves the first and last capture dates. It records the
input file hash and leaves affiliation `unknown`.

```python
from govdomains import Classifier, Snapshot

snapshot = Snapshot.load("old-cisa.json")
result = Classifier(snapshot.evidence).classify_one("agency.gov", as_of="2024-07-01")
```

`as_of` includes only observations dated at or before that day. It does not infer
continuous ownership, apply source removals, or certify the host's status on
that date. Undated rules are excluded from historical queries by default.
`allow_undated_rules=True` (CLI: `--allow-undated-rules`) explicitly extrapolates
them and marks the affected results. User-supplied `Rule` objects can instead
specify `valid_from` and exclusive `valid_to` dates.

Without `as_of`, rules are evaluated against today's UTC date, and the result
records `evaluated_on`. Dated rules outside their interval do not apply.

Merging snapshots keeps the union of their observations. An older positive
therefore persists even if a newer list omits the host, and contrary observations
can conflict. Keep separate snapshots when comparing list membership over time.
A host's first and last crawl timestamps record sightings; they do not define
an ownership interval.

## Files and reproducibility

Snapshots store evidence and source metadata in portable JSON, with a schema
version and SHA-256 integrity check. Saving replaces the file atomically, and
loading rejects corrupt snapshots. Repeated identical evidence is deduplicated.

CSV export creates one row per normalized observed hostname, with evidence and
matched rules encoded as JSON columns. A companion `.manifest.json` records the
input snapshot and rule hashes, filters, counts, source metadata, and CSV hash.
Each hostname remains a separate row, so the row count is not an institution
count. The completeness of any exported population is unknown.

The bundled CISA and Govdirectory data are licensed under CC0-1.0. Their
manifest records input hashes, source URLs, dates, and counts. The loader checks
each Parquet table's checksum, Arrow schema, dates, required values, uniqueness,
and counts before returning evidence. The package ships no crawl URL inventory
or website content. It supports India and GSA imports, but does not bundle those
lists. Imported data retain their source's license and redistribution conditions.
The package code is licensed under Apache-2.0.

## Development

```sh
uv sync --all-groups
make ci
make ci-docker
```

`make ci` runs Ruff, Pyright, docstring checks, tests, Sphinx with Furo, and
distribution validation. `make check` runs the full preen conformance check.
Tests block network access. They exercise installed-package behavior,
normalization, conflicts, historical filtering, source parsing, CLI roundtrips,
streaming collection, pagination, checkpoints, failure recovery, bundled data
integrity, and parsing of archived Govdirectory pages.

Docker CI uses the standard `python:3.14-slim` image; override `PYTHON_IMAGE` to
test another supported version. GitHub CI tests Python 3.14 through py-canon's
shared workflow.

## Validation status

The classifier is an alpha implementation and has not been independently
benchmarked. Validation needs independently annotated examples across
jurisdictions, languages, conventional and nonstandard namespaces, shared
hosts, and ambiguous public bodies. It should measure pattern-only, list-only,
and combined classification separately from how many candidate hosts each
collection method finds.

The [changelog](https://themains.github.io/govdomains/changelog.html) records
development history.
