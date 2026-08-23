# Conservation Modality Source Assessment

## Initial authoritative findings

Ensembl documents that its GERP conservation scores are calculated per genomic base from multiple alignments, with separate species-group alignments and constrained elements derived from the same framework.[1] This makes the data suitable for an **offline genomic-coordinate feature artifact** if the application expands its canonical variant input to include validated chromosome and genomic position. It is not a direct protein-residue score and therefore cannot safely be attached to the current amino-acid-only input without a versioned transcript/genome mapping layer.

ConSurf presents a web service for evolutionary conservation profiles of proteins that accepts a PDB/UniProt identifier or sequence and requires job submission data.[2] Its interactive server interface makes it unsuitable as an inference-time dependency for protected case data. It remains a possible **offline batch-source candidate** only if its terms permit reproducible bulk use and its per-residue mapping/coverage can be packaged into a versioned private artifact.

## Design conclusion

The first implemented conservation foundation will use a provider-agnostic artifact schema and deterministic transcript/residue mapping checks. No public external conservation endpoint will be called during analysis. A future ingestion implementation must document source version, license, coordinate system, checksum, mapping coverage, and missingness behavior before a real score artifact is accepted.

## Kaggle execution note

The first private Kaggle script run failed before data processing because Kaggle scripts execute only the configured entrypoint and did not expose an adjacent helper module as an importable file. The retry will use a self-contained entrypoint generated from the validated builder source. The dependency pin will also avoid downgrading Kaggle's preinstalled Arrow stack; only `pyBigWig` will be added at runtime.

The self-contained retry reached the remote source download and failed with an HTTP 404 for the initially configured BigWig URL. No artifact was created and no synthetic fallback was used. The next retry will first resolve the canonical published UCSC filename from the current directory listing, then record that exact URL and checksum in the output manifest.

The canonical artifact URL was resolved with a byte-range request: `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/phyloP100way/hg38.phyloP100way.bw` responded successfully. The earlier filename incorrectly duplicated the `100way` component.

The v3 private Kaggle build successfully downloaded the corrected 9.87 GB UCSC source but failed during lookup with `RuntimeError: Invalid interval bounds!` at `pyBigWig.values`. The next builder revision validates a normalized contig against the BigWig chromosome map, maps mitochondrial `MT` to `chrM` only when present, and treats out-of-bounds coordinates as unscored rather than inventing a value. It also writes the exact count of excluded coordinates to `conservation_build_report.json` alongside the strict checksum-and-coverage manifest.

The v4 private Kaggle run completed on 2026-08-23. Its retained artifact is `clinvar-grch38-phylop100way-20260823-055932`, derived from UCSC GRCh38 100-vertebrate phyloP BigWig `hg38.phyloP100way.bw` (SHA-256 `445fa3473c94fc209a6854692143371a57c05a387241e3de55933032ac024973`) and the NCBI ClinVar tab-delimited variant summary. The strict artifact contains 3,884,942 candidate records, 3,884,846 non-null scores, and a Parquet SHA-256 of `9127dbf51fd07dbb097b3e870ebdf60f360eb0a685b1074aadf169481b34a957`. The companion build report records 356 BigWig contigs and zero records excluded for out-of-bounds coordinates.

UCSC states that Genome Browser data files and database tables are freely available for public and commercial use, while asking users to cite its publications and respect any assembly-specific source restrictions.[3] The UCSC phyloP100way directory describes the GRCh38 score source as PHAST phyloP results for a 99-vertebrate alignment to human and identifies the current BigWig filename.[4] ClinVar requests attribution when its data are redistributed and explicitly states that its information is not intended for direct diagnostic use without genetics-professional review.[5] These provenance and safety requirements must be retained in any private Hugging Face dataset card; the artifact remains research-only and cannot change the deployed sequence-only release.

## Masked fusion shadow research run

The validated artifact subsequently supported the completed private Kaggle masked sequence-plus-phyloP fusion run `anamitrasarkar007/locus-grch38-phylop-masked-fusion-shadow-v1`. Its source, checkpoints, held-out metrics, calibration, leakage report, and non-activation promotion gate were retained in Kaggle Outputs and then verified in dedicated private Hugging Face repositories. The result is `shadow` only and remains prohibited from clinical use or protected activation pending independent expert review. The detailed run record is retained in [the fusion shadow run report](./conservation-fusion-run-report.md).

## References

[1] [Ensembl, “Conservation scores and constrained elements”](https://www.ensembl.org/info/genome/compara/conservation_and_constrained.html)

[2] [ConSurf, “Evolutionary conservation profiles of proteins”](https://consurf.tau.ac.il/)

[3] [UCSC Genome Browser, “Genome Browser Licensing”](https://genome.ucsc.edu/license/)

[4] [UCSC, “GRCh38 phyloP100way download directory”](https://hgdownload.soe.ucsc.edu/goldenPath/hg38/phyloP100way/)

[5] [NCBI ClinVar, “Accessing and using data in ClinVar”](https://www.ncbi.nlm.nih.gov/clinvar/docs/maintenance_use/)
