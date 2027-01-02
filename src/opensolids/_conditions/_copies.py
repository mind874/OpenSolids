"""Reviewed copies of sources behind the earlier profile recipes.

The release never bundles the source documents. The optional source verifier
checks each file digest before looking for the selected values.
"""

COPIES = {
    "assda-ss316": "f8008ebe1d6d4bfb9c13c26290cb1894c0129b2171b8cf81b5664d01184b8bd1",
    "assda-ss316l": "f8008ebe1d6d4bfb9c13c26290cb1894c0129b2171b8cf81b5664d01184b8bd1",
    "aurubis-c18150": "3819330cfaa85a0b6d43a94e77cf583284de97d4f93b5ffccf961f3963b79377",
    "cda-c10100": "7e9af714967d4d49201d0e3525df534b0ee8cf98cdc697020ce869d52f496b0d",
    "cda-c11000": "3fe083ffe9098c9c02e62dc5eb8183024c178825d2a547830af2a56c18e8c018",
    "dao-t6511": "7d109d05308824b5f695a539792731fb5c00dbb90248456bc997667c11bd78eb",
    "eos-alsi10mg": "5af0eb6a8884baaaeed3850260b651abe14dcdd3d8d9ea39e937496fe992c41f",
    "failla-718": "f9bcfe717f24522806a8d1ea7c1993ae06a994deaa84f774cacfdbbaa6f22cd5",
    "ferraiuolo-c18150": "d2a7d05e33d3ca83eebb168a2f3f0af68fe2db8f514209b72c3f404cc32c88b7",
    "hu-6061-t6": "d6275c85a11a63bdfd1cd61390ae196f16d7f1ad2def618755f983ae19d06ec2",
    "kaiser-6061": "5d55817875fae88e57021a67999ad866f87b491f9586619ef507eb2a3b7c161a",
    "malmelov-625": "bca5f41112d1c3040a4f4f86aa1f8625208ad54e03da5a2e422305de3c49b500",
    "moose-316": "11b5dc2efd5d12885eebee5c0b9def05bad7f811e1fe27b197b930ce2115202f",
    "nain-316l": "e2d542a05a129678228ee7dfd942405483778978ea3367f315c8117bedbb8264",
    "nist-srm736": "4a76360a7bde1f58a53d38c6e2af7bfe8bda80a53c624e4913020666d7961bd3",
    "rong-6061": "5cba745087842b36b8adff09f184f06a38ca85c8abae21bb87e1ee630f0de52c",
    "rosito-ram2": "6c1800b99ac6df40a75682787155d26f029c7bec893fc827c07112226fff3146",
    "su-etp": "d8d51519df1686f6eb99d0defbd7f5ed07f7c9fa0da1e23cbdd3bc84b8ee8f83",
    "vonka-a": "f068d22f4a645834a997115bd6787dedb6f28770a47835b011df953aab2e0e7c",
    "vonka-h": "f068d22f4a645834a997115bd6787dedb6f28770a47835b011df953aab2e0e7c",
    "vonka-x": "f068d22f4a645834a997115bd6787dedb6f28770a47835b011df953aab2e0e7c",
    "wsu-ram2-t62": "16b9d2efc593d53f955170900b8405c99dcf0600b0b2841dfe5b57fb3627103d",
    "wu-alsi10mg": "6f0fc745f995c5f469521de2a0bcb6fe8cb98a1d0ccf2c9ade045295e43ba049",
}

# Alternate access paths checked against the cited editions.
ALTERNATES = {
    "dao-t6511": "https://www.mit.edu/~mingdao/papers/Acta_2001_Ind_ForRev.pdf#page=11",
    "moose-316": "https://raw.githubusercontent.com/idaholab/moose/2024-03-08/modules/solid_properties/src/solidproperties/ThermalSS316Properties.C",
}


# These are normalized numeric controls from the cited tables. They pin
# the transcription without implying possession of the original bytes.
_CONTROLS = {
    "chen-tables": "7138d88a2b377892bed84c8c0eb9b2f4e2738b80b4d11fd0cdc2f709e31592e7",
    "inco-2978-316": "5dfa265b78ddc057defdd57617eff6e2a91aaffa0896db59841b8644193fc046",
    "inco-2980-316": "cb55a16077e9adc83ba3addff867a7f59bfc028cd663f63df82dc9e5eb586bc4",
    "outokumpu-supra": "0268a90b5d2ed1aebc46f633d615ce3c8e137761a2f7dd45ac37e67f79572a7a",
}


def source_copy(name):
    if name in ("snp-718", "snp-84"):
        # Independent check and previous edition verification in tools/handbook_tables.py.
        return {
            "source_sha256": "acab337e7dcf88cc01ab15a70abab0978a0d2c94c827ffcd709bcfb54c305021",
            "source_hash_basis": "Original NASA PDF, Rev. 3.1. Edition hash retained from the existing handbook checker.",
        }
    control = {
        "chen-42": "chen-tables",
        "chen-84": "chen-tables",
        "outokumpu-ss316": "outokumpu-supra",
        "outokumpu-ss316l": "outokumpu-supra",
    }.get(name, name)
    if control in _CONTROLS:
        return {
            "source_sha256": _CONTROLS[control],
            "source_hash_basis": f"Normalized numerical cells in tests/fixtures/{control}.csv (UTF-8, LF). PDF bytes not pinned.",
        }
    if name not in COPIES:
        return {}
    basis = "Original document"
    if name.startswith("cda-"):
        basis = "Original CDA web page, archived HTML"
    if name == "moose-316":
        basis = "Release 2024-03-08 source file, " + ALTERNATES[name]
    return {"source_sha256": COPIES[name], "source_hash_basis": basis}
