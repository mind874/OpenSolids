"""Build the source-specific attribution sheet carried in every distribution."""

from __future__ import annotations

import argparse
from pathlib import Path

from opensolids import _profiles as historical
from opensolids import conditions, get, observations
from opensolids.providers._pack_io import PACKAGES

ROOT = Path(__file__).resolve().parents[1]

INTRO = """# OpenSolids source notices

The OpenSolids software is distributed under GPL-3.0-only. See LICENSE. Individual datasets retain the terms and attribution of their original sources. Keep the applicable notices, links, edition, locator and description of changes with any extracts. No source endorses OpenSolids or certifies the results for engineering use.

OpenSolids distributes selected numerical facts, normalized conditions, equations, annotations and unit conversions. The original articles, reports, workbooks and local research database are outside the distribution. Results are provided without a design basis or warranty. A review hold remains a reason to withhold a result from numerical models.

## Cryogenic equations

Source — National Institute of Standards and Technology (NIST), [Cryogenic Material Properties](https://trc.nist.gov/cryogenics/materials/materialproperties.htm). See the [NIST terms for data](https://www.nist.gov/open/license). On 2026-12-29 OpenSolids transcribed source columns, converted to SI, intersected data and equation domains, assigned branch endpoints and added numerical checks. The resulting calculations are an OpenSolids adaptation. Users are responsible for checking accuracy, currency, suitability and the terms of any cited third-party works. Each record links to the table used.

## NIST non-SRD material

Republished courtesy of the National Institute of Standards and Technology. The [NIST notice and terms for other NIST data and works](https://www.nist.gov/open/license) apply to the NIST employee contributions outside Standard Reference Data. They include the applicable NIST portions of the rotating-beam logbook and AM Bench data. Other contributors retain their separate rights.

NIST is a U.S. federal agency. Under 17 USC §105 its employees’ federal works have no U.S. copyright. Foreign rights may apply. Where NIST holds foreign copyright, its terms grant worldwide, royalty-free, nonexclusive rights to reproduce, publish, adapt and distribute in any medium or authorize others to do so. Acknowledge NIST, identify adaptations and their dates, and review and accept the linked terms before use.

NIST supplies the data as is, without express, implied or statutory warranty, including as to quality, accuracy, suitability, infringement, reliability, usefulness or results. Its terms release NIST from liability for indirect, special, incidental or consequential losses arising from use or inability to use the data, including business losses, whether foreseeable or otherwise. Consult the linked notice for the complete statement. OpenSolids made its adaptations on 2026-12-29.
"""


# Names are attached to the specific numerical adaptations. The article
# licenses do not imply a license for third-party information cited within them.
CREDITS = {
    "su-etp": "Zhanzhan Su, Zhengqiang Zhu, Yifu Zhang, Hua Zhang and Qiankun Xiao",
    "hu-6061-t6": "Yang Hu, Weichi Pei, Hongchao Ji, Rongdi Yu and Shengqiang Liu",
    "rong-6061": "Rong, Huang and Wang",
    "yilmaz-6061": "Burak Yilmaz, Haoyang Li, Faezeh Hosseini, Mostafa Yakout and James D. Hogan",
    "ferraiuolo-c18150": "Michele Ferraiuolo, Venanzio Giannella, Enrico Armentani and Roberto Citarella",
    "rosito-ram2": "Michele Rosito, Matteo Vanzetti, Elisa Padovano, Flavia Gili, Roberta Sampieri, Federica Bondioli and Claudio Francesco Badini",
    "wu-alsi10mg": "Chongjun Wu, Weichun Xu, Shanshan Wan, Chao Luo, Zhijian Lin and Xiaohui Jiang",
    "failla-718": "David P. Failla Jr., Matthew J. Dantin, Chuyen J. Nguyen and Matthew W. Priddy",
    "malmelov-625": "Andreas Malmelöv, Andreas Lundbäck and Lars-Erik Lindgren",
    "nain-316l": "Vaibhav Nain, Thierry Engel, Muriel Carin and Didier Boisselier",
    "hayward-316l": "Mason D. Hayward, Md Shafayet Alam, Likun Sun, Erica P. Murray, Matthew A. Steiner and Gabriela Petculescu",
    "chen-42": "Chen et al. (full attribution under sx-chen)",
    "chen-84": "Chen et al. (full attribution under sx-chen)",
    "bam-316l-sheet": "Rehmer et al. (full attribution under ss-bam)",
    "bam-316l-geometry": "Rehmer et al. (full attribution under ss-bam)",
    "bam-718-geometry": "Rehmer et al. (full attribution under el-bam-in718)",
}


def profile_notices():
    additional = {}
    for name in historical.profiles():
        for item in historical.get(name).describe()["series"]:
            if item["material_ids"] or item["row_ids"]:
                continue
            source = item["source"]
            additional[source["identifier"]] = source
    yield "## Source tables and historical recipes"
    yield (
        "OpenSolids selected numerical facts, converted units, preserved source conditions and added "
        "explicit temperature assumptions, fixed-group means, linear interpolations and proxy rules on 2026-12-30. "
        "One value was read from Fig. 4 of Rosito et al. for the RAM2 density approximation. "
        "On 2027-01-01 OpenSolids computed separate CuCrZr sheet estimates from Fig. 3.4 in "
        "J. Voňka, Materials and their application in low temperature parts of STM microscope (Brno, 2011). "
        "The new grids use the measured markers, excluding predictions based on resistance ratios. "
        "The original material descriptions, artwork and test reports are excluded. "
        "The reference and observation notices above also apply when a profile uses these records."
    )
    yield (
        "### Open sources and adaptations\n\n"
        "These articles and datasets use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). "
        "Check third-party material separately.\n\n"
        + "\n".join(
            dict.fromkeys(
                f"- {credit}. [{additional[key]['locator']}]({additional[key]['url']})."
                for key, credit in CREDITS.items()
            )
        )
    )
    yield (
        "The expansion record historically offered as a proxy for C10100 uses [NIST SRM 736](https://tsapps.nist.gov/srmext/certificates/archives/736.pdf) "
        "with a grade assignment from [NIST Monograph 177, Table 7.8, reference 71](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nistmonograph177.pdf#page=290). "
        "The tabulated fit columns were transcribed and linearly interpolated on 2026-12-30. The NIST acknowledgment and terms above apply."
    )
    yield (
        "### NASA material handbook\n\n"
        "Justin L. Milner, Peter Karkos and Jessica Jane Bowers, [SNP-HDBK-0008, Rev. 3.1]"
        "(https://ntrs.nasa.gov/citations/20240004217), sections 2.1.1 and 4.1.1. "
        "NASA NTRS lists public use permitted. OpenSolids implemented selected Inconel 718 and "
        "GRCop-84 fits, restricted their domains and converted output units. "
        "The handbook, its underlying references and third-party material remain subject to "
        "[NASA STI terms](https://sti.nasa.gov/disclaimers/). No endorsement is implied."
    )
    yield (
        "### Other sources for selected factual values\n\n"
        "These publications and manufacturer documents remain subject to their own terms. "
        "No open license for the underlying documents or permission to reproduce their tables is asserted. "
        "Check terms before redistributing extracts.\n\n"
        + "\n".join(
            f"- [{source['locator']}]({source['url']})."
            for key, source in sorted(additional.items())
            if key not in CREDITS and key not in {"nist-srm736", "snp-84", "snp-718"}
        )
    )


def build():
    blocks = [INTRO.strip()]
    for provider, heading in [
        ("curated-public", "Journal tables"),
        ("ntrs", "NACA rod tests"),
    ]:
        package = PACKAGES[provider]
        content = (
            ROOT / "packages" / package / "src" / package / "NOTICE.md"
        ).read_text(encoding="utf-8")
        blocks.append("## " + heading)
        blocks.append(content.split("\n", 1)[1].strip().replace("\n## ", "\n### "))
    blocks.append("## Experimental observations and report extracts")
    blocks.append(
        "NIST AM Bench. Republished courtesy of the National Institute of Standards and Technology. "
        "The derived engineering stresses and review decisions are OpenSolids calculations. "
        "See [Moser et al.](https://doi.org/10.1007/s40192-023-00333-3) for testing and analysis. "
        "Check applicability and currency before reuse."
    )
    blocks.append(
        "NIST rotating bending. OpenSolids adapted the fatigue logbook counts, keeping the original "
        "end counts and identifying a common censoring threshold, four inferred runouts and one disputed count. "
        "The [methods paper](https://doi.org/10.1016/j.ijfatigue.2023.107872) and plotting software "
        "provide corroboration. The paper, software, vendor files and raw archive are excluded."
    )
    blocks.append(
        "AM Bench compression. Credit Robert Carson (Lawrence Livermore National Laboratory) and Lyle Levine "
        "(NIST) for the [MaCTO compression measurements](https://doi.org/10.18434/mds2-2681). "
        "OpenSolids transcribed specimen results and converted the stress magnitudes to SI. "
        "The NIST notice applies to the contributions of NIST employees."
    )
    blocks.append(
        "AlSi10Mg fatigue. The [Mendeley Data workbooks, v2](https://doi.org/10.17632/w4vsnk9z6w.2) "
        "supply the specimen and fatigue results under CC BY 4.0. The separate "
        "[methods paper](https://doi.org/10.1016/j.dib.2026.113449) is cited for experimental context only. "
        "Its text, figures and tables are excluded."
    )
    for source in observations.bundled().sources.values():
        author = source.attribution
        url = (
            "https://doi.org/" + author["doi"]
            if author.get("doi")
            else author["license_url"]
        )
        blocks.append(
            f"### {source.source_id}\n\n"
            f"{author['authors']}. [{source.title}]({url}). {author['version']}.\n\n"
            f"[{author['license'].rstrip('.')}]({author['license_url']}). {author['changes']}"
        )
    blocks.append(
        "For sx-chen, OpenSolids also reconstructed free strain from the selected Appendix A "
        "secants and the 20 °C reference. Each derived endpoint links to its original coefficient. "
        "For tm-chen, individual blocks remain separate. For tm-adamczyk, OpenSolids computes means of "
        "same-temperature measurements for one condition and interpolates within the measured range."
    )
    blocks.append(
        "No MIL-HDBK-5 numerical data are distributed. Source access or public hosting alone does not establish permission to redistribute another work."
    )
    blocks.extend(profile_notices())
    blocks.append("## Condition-specific additions")
    blocks.append(
        "On 2027-01-01 OpenSolids transcribed selected numerical facts, separately identified production histories, read chart markers, implemented bounded equations and converted units. Charts, text and full tables from the publications are excluded. See each data record for the precise locator, original units, method and limitations. Third-party works cited within the documents retain their own terms."
    )
    publications = {}
    for c in conditions():
        if c.id.startswith("study:"):
            for d in get(c.id).datasets:
                publications[d.source.identifier] = d
    for key, d in sorted(publications.items()):
        blocks.append(
            f"### {key}\n\n[{d.citation}]({d.source.url})\n\n{d.rights} [Source terms and context]({d.rights_url})"
        )

    return ("\n\n".join(blocks) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    target = ROOT / "NOTICE.md"
    content = build()
    if args.write:
        target.write_bytes(content)
    elif target.read_bytes() != content:
        raise ValueError(
            "Attribution sheet changed. Review all sources before updating."
        )
    print("Verified software, source and adaptation notices")


if __name__ == "__main__":
    main()
