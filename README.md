# OpenAlex Global Health Research Funding Pilot

**A reproducible, provenance-aware and equity-sensitive approach to mapping global health research funding**

## Overview

This repository documents an exploratory technical pilot using the OpenAlex API to investigate the coverage, completeness and classification of research funding metadata.

The pilot supports the development of a proposed research framework for analysing global health research awards, with particular attention to differences in data provenance, interdisciplinary research classification, geographical attribution and research-output linkage.

The central methodological question is:

**How do the completeness, provenance and classification characteristics of OpenAlex funding metadata influence our ability to describe the global distribution of health research awards?**

## Preliminary findings

The pilot was conducted in December 2026.

### 1. OpenAlex Awards provenance

An API-based audit identified:

- **15,686,539** award records.
- **441** provenance categories.
- Complete reconciliation between the total reported award count and the sum of provenance-group counts.
- **6,715,717** records (42.81%) originating from `crossref_work_funders`.

These are database records, not a verified census of unique grants or global research expenditure.

### 2. Metadata completeness

An exploratory sample of 60 awards was examined across three provenance sources: Crossref publication-derived records, NIH RePORTER-derived records and KAKEN.

Recorded award amount availability was:

| Provenance | Amount available |
|---|---:|
| Crossref work funders | 0/20 |
| NIH exporter | 16/20 |
| KAKEN | 20/20 |

Institutional country information was available for all 20 NIH and all 20 KAKEN sampled awards, but none of the 20 Crossref-derived records.

These preliminary findings suggest that metadata completeness varies by source. The sample is too small to support database-wide prevalence estimates.

### 3. Health research classification

Two alternative Health Sciences-domain definitions were tested using the Awards API.

| Definition | Award records |
|---|---:|
| Primary topic in Health Sciences | 1,403,689 |
| At least one topic in Health Sciences | 2,173,305 |

The broader definition identified **769,616 additional awards**, representing **35.41%** of the broader cohort.

These counts describe domain-based classifications, not a fully validated global inventory of health research funding.

### 4. Topic catalogue and preliminary validation

The complete OpenAlex catalogue of **4,516 topics** was retrieved, with unique identifiers and complete reconciliation.

The pilot also examined:

- Twelve purposively selected topic descriptions.
- Fifteen purposively selected award records.
- Cases involving clinical AI, health systems, zoonotic diseases and unrelated engineering research.

These exercises demonstrated the need for contextual classification rather than unvalidated keyword matching.

## Methodological approach

The pilot uses:

- Python and the OpenAlex REST API.
- Cursor pagination and grouped queries.
- Structured JSON and CSV extraction.
- Metadata completeness indicators.
- Source-provenance comparisons.
- Narrow and broad health-topic definitions.
- Preliminary topic and award-level adjudication.
- Reproducibility checks and extraction metadata.

## Research implications

The pilot identifies three methodological challenges:

1. **Metadata visibility:** awards differ in the availability of financial, institutional and geographical information.
2. **Thematic visibility:** health-related awards may be assigned to research domains outside Health Sciences, while some awards have no topic classification.
3. **Measurement validity:** recorded funding awards, funding acknowledgements, institutional links and actual research expenditure are not interchangeable.

These observations motivate a reproducible, provenance-aware framework for global health research funding analysis.

## Limitations

This is an exploratory technical pilot, not a completed global funding landscape study.

The small samples were selected for feasibility testing and methodological exploration. They do not establish database-wide metadata quality or classification accuracy.

The health-topic definitions require further validation, and recorded award amounts cannot automatically be interpreted as comparable research expenditure.

## Reproducibility and project status

**Status: Technical pilot completed in stages; public documentation and code verification in progress.**

The repository is being organised to include:

- Python extraction and analysis scripts.
- Query definitions and extraction metadata.
- Derived analytical tables.
- Topic-classification review materials.
- A concise technical report.
- Instructions for reproducing the analysis.

No private API credentials will be included.

## Data source

OpenAlex: https://openalex.org/

Awards documentation: https://help.openalex.org/data/awards/

Topics documentation: https://help.openalex.org/data/topics/

## Research objective

The longer-term objective is to develop an open, reproducible and equity-aware framework for describing global health research funding awards and assessing how metadata limitations influence their interpretation.

The research aims to contribute to more transparent funding intelligence and provide actionable recommendations for improving the usability of open research funding metadata.

---

*Research pilot: December 2026. Findings reflect the OpenAlex database at the time of extraction and may change as its records and classification systems are updated.*

Technical pilot report

The preliminary technical investigation is documented in the following report:

OpenAlex Technical Pilot Report (PDF)

The report presents the API extraction methods, provenance audit, metadata completeness assessment, health research cohort comparisons, preliminary topic and award-level validation, reproducibility checks and methodological limitations.

It represents an exploratory proof of concept rather than a completed global health research funding landscape analysis.
