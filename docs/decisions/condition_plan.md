# Condition identity and simulation coverage

## Audit of 0.8.0

Start from revision [870648d](https://github.com/mind874/OpenSolids/tree/v0.8.0). The reference registry already has 81 numerical records, immutable IDs, revocation checks, 460 discrete values and 21 equations. The observation catalog separates 3,161 results into 204 conditions with source links, holds and original units. Keep those APIs and the conversion, temperature, model and integrity checks. The family coverage table describes discovery. It cannot certify a temperature interval.

[All 27 profile recipes](../migration/profile-audit-0.8.0.csv) used 270 series. The old selector tried every eligible source at **each coordinate**. Its array warning could never protect independent scalar calls. `tools/audit_profiles.py` probes every endpoint, isolated point, ambient boundary, adjacent representable temperatures and open cell. It found [74 series switches with no intervening gap](../migration/transitions-0.8.0.csv) in 16 profiles. This counts switches in both directions around isolated points. Different labels at one temperature flag a need for review. They are not by themselves evidence of an incompatible build.

- CuCrZr AM at 293, 293.01 and 293.15 K moved from the Kim direct-aged build to Voňka wrought sheet and then to an ambient extension of a Bhandari solution treatment. The last measurement begins at 298.15 K.
- AlSi10Mg AM at 373.14 and 373.15 K moved from a simulation input to an as-fabricated sample. At 398.15 K a mechanical test on a stress-relieved bar and a model for Poisson ratio were also selected. Its as-built surface describes a finish.
- Other risks include fixed means across different build numbers, assuming an unspecified temperature lies in an ambient band, transfer between product forms, and changing the reference length for thermal strain.

## Implementation sequence and acceptance criteria

1. Register condition identities independently of property availability. Keep route, product, build, orientation, alloy modifications, surface and ordered process history separate. Require an explicit compatibility decision for any grouping. Fail closed on a new unclassified input.
2. Map the old recipes to their individual sources. Preserve historical hashes and a migration path. Keep old numerical selection out of current decision paths. Regression tests exercise both counterexamples and every registered condition.
3. Use one resolver for names, filters, profiles and numerical evaluation. A generic name lists alternatives when needed. Easy and engineering views choose the same identity. Unreported quantities stay unknown.
4. Compute coverage as sets of intervals and isolated points. Report the missing complement, intersections, assumptions and analysis dependencies consistently in Python, JSON, CLI and the offline guide.
5. Add only source-checked data. Preserve direct tables, readings from charts, derived values, test definitions and uncertainty separately. Require reproducible extraction controls, source terms and a per-condition matrix.
6. Reuse the existing scalar and array units and precision rules. Test derivatives and primitives against independent controls, benchmark repeated and bulk calls and verify snapshot and thread behavior.
7. Generate discovery, plots, comparisons and downloadable data from the same condition catalog. Check local navigation without network access. Keep each gap visible.
8. Retain full loading histories, censoring and specimen IDs. Offer constitutive calculations only for explicit assumptions with a declared validity domain.
9. Keep uncertainty semantics intact. Track both materials and interface test conditions for interface data. Verify all generated assets and an isolated wheel before delivery.

The [NIST metadata guidance](https://www.nist.gov/publications/additive-manufacturing-data-and-metadata-acquisition-general-practice) informs the separation between manufacturing parameters, test context and results. A condition matching a request does not establish its suitability for a part. Coverage indicates whether requested inputs can be evaluated under the recorded constraints.
