# OpenAlex Global Health Funding Pilot: Offline validation note

**Validation date:** 16 December 2026  
**Scope:** 60 saved OpenAlex award records (20 each from `crossref_work_funders`, `nih_exporter`, and `kaken`) and the derived analytical CSV tables supplied by the researcher.  
**Method:** Re-execution of the original `openalex_geography_audit.py` and `openalex_topic_exploration.py` against the saved JSON records in an isolated directory; comparison with original CSV outputs. A separate standard-library verification script also reconstructed all four derived tables, including `field_completeness.csv`. No live OpenAlex API requests were made.

## Findings

| Derived output | Rows | Offline verification |
|---|---:|---|
| `field_completeness.csv` | 27 | All records and values matched |
| `geography_record_indicators.csv` | 60 | Exact row and byte match from original script |
| `geography_summary.csv` | 21 | Exact row and byte match from original script |
| `topic_exploration.csv` | 60 | Exact row and byte match from original script |

All 60 sample award IDs are unique within and across their respective three sources in the provided sample. The 40 awards with primary topic classifications consisted of 17 in Life Sciences, 10 in Health Sciences, 7 in Physical Sciences, and 6 in Social Sciences. The other 20 records from the sampled Crossref provenance group lacked assigned topics.

### Geography and amount indicators

| Provenance | Institution country code | `recipient_countries` populated | USD amount recorded | Reported linked-output count > 0 |
|---|---:|---:|---:|---:|
| Crossref work funders | 0/20 | 0/20 | 0/20 | 20/20 |
| NIH exporter | 20/20 | 0/20 | 16/20 | 10/20 |
| KAKEN | 20/20 | 0/20 | 20/20 | 11/20 |

All 60 observed `recipient_countries` values were empty arrays. All NIH and KAKEN `institution_awarded` values in this sample contained `country_code` information. These are **distinct dimensions of geographic information**; empty `recipient_countries` does not mean an award has no geographical attribution. Institution country does not automatically establish the ultimate location of research expenditure or beneficiaries.

### Important corrections for public documentation

1. **Source population field:** `sampling_metadata.json` has `source_population_count: 20` for each source, but the query used `sample=20`, and the returned count is 20. Treat this as a *returned sampled count*, **not** the total number of awards in each provenance source. Keep original extraction metadata as historical evidence; in derived documentation clarify this field instead of presenting the number as source size.
2. **Sample design:** 20 awards per source, seed `20261216`, exploratory; sample results are not population-wide completeness estimates. Crossref's publication-derived origin makes funded output linkage structurally different from direct award-source records.
3. **Topic meaning:** The domain distribution covers only the 40 classified awards in this sample, not a representative count of global health awards.
4. **Reproducibility boundary:** The offline test verifies saved-data transformations. It does not prove stable future API query results, validate all 15+ million OpenAlex award records, or resolve research funding amount comparability.
5. **Credential/privacy review:** No API key is needed for offline validation. Review raw API payloads for confidential or identifying information and relevant data-use conditions before public release.

## How to reproduce

From the repository root (where `scripts/`, `data/raw/`, and `data/derived/` are present):

```bash
python3 scripts/openalex_offline_verify.py
```

The verifier uses only the Python standard library, reads three original award sample JSON files, reconstructs four derived tables in memory, and compares them with the saved CSV tables. It does not change the outputs or use the API.

**Original data source:** https://openalex.org/  
**API documentation:** https://docs.openalex.org/  
**Data extraction metadata:** `data/raw/sampling_metadata.json` (extracted 16 December 2026 UTC).
