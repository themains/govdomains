# Changelog

## Unreleased

- Extract external links from saved HTML with their source, date, anchor text and surrounding context.

- Score captured text or HTML with piedomains independently of hostname evidence.

- Add the opt-in UScityURL municipal website list by Cai, Huang and Decaminada (CC BY 4.0).

- Add optional www matching for registered domains with exact list evidence.

- Stop Common Crawl resumes if the index page count has changed. The existing checkpoint stays intact.
- Reject duplicate column names in list and crawl imports.
- Preserve CISA suborganization names in imports and restore 870 values in the bundled snapshot.
- Read an address's hostname and page scope in one parse. Surrounding whitespace no longer changes page scope. Bare hostnames whose query or path contains a URL, and percent-encoded international hostnames, are now accepted. URLs that name a one-label host, such as `https://http//agency.gov`, are now rejected.
- Rebuild the Govdirectory tables from the same archives. Six agencies with percent-encoded hostnames are added, and two malformed listings recorded as a host named `http` are removed.
- Saved snapshots and CSV exports get ordinary permissions. They were readable only by their owner.
- Adopt py-canon shared workflows, uv/uv_build, dependency groups, Ruff, Pyright, and strict pytest settings; require Python 3.14 or newer.
- Add Sphinx/Furo documentation with a README include, generated API pages, and executable guide examples.
- Remove the redundant implementation specification and legacy setuptools/Flake8 configuration.
- Name the Python list-import option `source_format`; the CLI flag remains `--format`.

- Bundle current CISA/Govdirectory snapshots and separately selectable undated research extracts as validated Parquet tables.
- Add offline Python and CLI list loading, with provenance, scope, hashes, counts, and source licenses.
- Archive current Govdirectory jurisdiction pages and pinned CISA CSV responses; rebuild tables offline from raw archives.
- Preserve original source website addresses, Govdirectory entity links, source update dates, and CISA city names.
- Extract 170 notebook-derived hostname patterns with explicit heuristic provenance.
- Add offline classification with source evidence, abstention, conflicts, and date filters.
- Import CISA, GSA, Indian-directory, Govdirectory, and custom CSV/TSV files.
- Fetch current CISA and GSA lists explicitly.
- Collect unique Common Crawl hosts with pagination, request retries, and checkpoints.
- Save integrity-checked evidence snapshots and export hostname estimates with manifests.
- Add local and Docker checks plus CI across Python 3.11–3.14.
