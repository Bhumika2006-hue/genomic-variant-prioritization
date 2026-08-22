import { describe, expect, it } from "vitest";
import { parseImportText } from "./NewAnalysis";

describe("parseImportText", () => {
  it("parses the documented JSON shape and deduplicates HPO terms", () => {
    const result = parseImportText(JSON.stringify({ variants: [{ gene: "SCN1A", transcript: "NM_001165963.4", proteinPosition: 123, referenceAminoAcid: "A", alternateAminoAcid: "V" }], hpoTerms: ["HP:0001250", "hp:0001250"] }));
    expect(result.errors).toEqual([]);
    expect(result.variants[0]).toMatchObject({ gene: "SCN1A", proteinPosition: "123", alternateAminoAcid: "V" });
    expect(result.hpoTerms).toEqual(["HP:0001250"]);
  });

  it("parses TSV rows and standalone HPO terms", () => {
    const result = parseImportText("gene\ttranscript\tposition\tref\talt\nSCN1A\tNM_001165963.4\t123\tA\tV\nHP:0001250");
    expect(result.errors).toEqual([]);
    expect(result.variants).toHaveLength(1);
    expect(result.hpoTerms).toEqual(["HP:0001250"]);
  });

  it("returns actionable feedback for unsupported rows", () => {
    const result = parseImportText("not-a-supported-row");
    expect(result.variants).toHaveLength(0);
    expect(result.errors[0]).toContain("Could not parse");
  });
});
