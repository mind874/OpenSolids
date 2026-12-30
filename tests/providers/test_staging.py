import hashlib
import json

import pytest

import opensolids as osl
from opensolids.providers import NTRSOpenAPIProvider
from opensolids.providers.mil_hdbk_5 import import_local as mil
from opensolids.providers.ntrs_openapi.compliance import (
    is_safe_for_numeric_extraction,
    license_fields,
    restricted_citations,
)
from opensolids.providers.ntrs_openapi.sync import sync_ntrs

CITATION = {
    "id": "20040035594",
    "title": "Test title",
    "disseminated": "DOCUMENT_AND_METADATA",
    "distribution": "PUBLIC",
    "copyright": {
        "determinationType": "GOV_PUBLIC_USE_PERMITTED",
        "containsThirdPartyMaterial": False,
    },
}
RESTRICTED = {"results": [{"id": 20040035594, "disseminated": "NONE"}]}
MID = "al-6061-t6-rod-continuous-300f-100h"


@pytest.mark.parametrize(
    "extra",
    [
        {"containsThirdPartyMaterial": True},
        {"distribution": None},
        {"disseminated": "METADATA_ONLY"},
        {"distribution": "RESTRICTED"},
        {"copyright": None},
        {"copyright": {}},
        {"copyright": {"determinationType": "GOV_PUBLIC_USE_PERMITTED"}},
        {
            "copyright": {
                "determinationType": "GOV_PERMITTED",
                "containsThirdPartyMaterial": False,
            }
        },
        {
            "copyright": {
                "determinationType": "PUBLIC_USE_PERMITTED",
                "containsThirdPartyMaterial": "False",
            }
        },
        {
            "copyright": {
                "determinationType": "PUBLIC_USE_PERMITTED",
                "containsThirdPartyMaterial": 0,
            }
        },
        {
            "copyright": {
                "determinationType": "PUBLIC_USE_PERMITTED",
                "containsThirdPartyMaterial": True,
            },
            "containsThirdPartyMaterial": False,
        },
    ],
)
def test_missing_conflicting_or_restricted_metadata(extra):
    assert is_safe_for_numeric_extraction(CITATION)
    assert license_fields(CITATION)["containsThirdPartyMaterial"] is False
    entry = {**CITATION, **extra}
    assert not is_safe_for_numeric_extraction(entry)
    assert restricted_citations({"results": [entry]}) == {"20040035594"}


def test_snapshot_policy_matches_audited_ntrs_metadata():
    import csv
    from pathlib import Path

    with Path("tests/fixtures/verification/ntrs_snapshot.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        metadata = {
            "copyright": {
                "determinationType": row["determination_type"],
                "containsThirdPartyMaterial": json.loads(row["nested_third_party"]),
            },
            "distribution": row["distribution"],
            "disseminated": row["disseminated"],
        }
        expected = row["citation_id"] not in ("20205003675", "20210010991")
        assert is_safe_for_numeric_extraction(metadata) == expected


@pytest.mark.parametrize(
    "payload",
    [
        {"results": [], "total": 1},
        {"results": [], "stats": {"total": 1}},
        {"results": [], "total": {"value": 0, "relation": "gte"}},
        {"results": [], "hasMore": True},
        {"results": [], "success": False},
        {"results": [], "stats": {"estimate": True}},
        {"results": [{}]},
        {"results": [{"id": 1, "citationId": 2}]},
        {"citations": [{"id": "bad-name"}]},
        {"results": [], "citations": [{"id": "1"}]},
        {},
    ],
)
def test_partial_and_conflicting_feeds_fail(payload):
    with pytest.raises(ValueError):
        restricted_citations(payload)


@pytest.mark.parametrize("order", ["early", "late"])
def test_withdrawals_survive_registration_order_and_cached_handles(order):
    reg = osl.ProviderRegistry()
    provider = NTRSOpenAPIProvider()
    if order == "early":
        assert reg.apply_redistributions(RESTRICTED) == ()
    reg.register(provider)
    if order == "late":
        mat = reg.material(MID)
        curve = mat.curve("sigma_y")
        assert len(reg.apply_redistributions(RESTRICTED)) == 16
        for operation in (
            lambda: mat.sigma_y(422),
            lambda: curve(422),
            lambda: curve.model.evaluate(422),
        ):
            with pytest.raises(osl.WithdrawnError):
                operation()
    assert not reg.search("", include_provider_records=True)
    assert not provider.list_material_ids()
    assert not reg.apply_redistributions({"results": [CITATION]})
    with pytest.raises(osl.WithdrawnError):
        reg.material(MID)


class Client:
    def get_citation(self, key):
        return CITATION

    def get_redistributions(self, since):
        assert since == "2026-01-01"
        return RESTRICTED


def test_sync_stages_metadata_and_applies_withdrawals_to_supplied_registry(tmp_path):
    reg = osl.ProviderRegistry({"ntrs": NTRSOpenAPIProvider()})
    kwargs = {"since": "2026-01-01", "client": Client(), "registry": reg}
    for ids in ([".."], ["20040035594", "20040035594"], ["9999"]):
        with pytest.raises(ValueError):
            sync_ntrs(tmp_path, curated_citation_ids=ids, **kwargs)
    result = sync_ntrs(tmp_path, curated_citation_ids=["20040035594"], **kwargs)
    assert result["status"] == "staged"
    assert result["restricted_citation_ids"] == ["20040035594"]
    assert not reg.list_canonical_material_ids()
    staged = json.loads(next((tmp_path / "sources").glob("*.json")).read_text())
    assert staged["metadata"]["safe_for_numeric_extraction"] is False
    assert restricted_citations(
        json.loads((tmp_path / "withdrawals.json").read_text())
    ) == {"20040035594"}
    with pytest.raises(ValueError, match="empty"):
        sync_ntrs(tmp_path, **kwargs)


@pytest.mark.parametrize(
    "text",
    [
        "1 2\nOther section\n3 4",
        "2 2\n2 1",
        "1 2\n3 1e9999",
        "1 2\n3 1e-999",
        "1 2\n3 1.000000000000000003",
        "1 2\n300.000000000000000001 4",
        "1 2",
        "72 1\n\n73 2",
        "1 2 3\n4 5",
    ],
)
def test_table_parser_rejects_mixed_blocks_and_ambiguous_rows(text):
    with pytest.raises(ValueError):
        mil.parse_two_column_table(text)


@pytest.mark.parametrize(
    "header, t_unit, unit",
    [
        ("Temperature °F   k W/(m*K)", "K", "W/(m*K)"),
        ("Strength (MPa) Temperature (K)", "K", "MPa"),
        ("Temperature K   Strength MPa", "K", "Pa"),
        ("Temperature K   Strength ×10³ MPa", "K", "MPa"),
        ("Temperature K   Strength 10⁻³ MPa", "K", "MPa"),
        ("Temperature K   Strength MPa", "K", ""),
        ("Temperature K   Strength MPa", "mK", "MPa"),
        ("Temperature K or °F   Strength MPa", "K", "MPa"),
        ("Temp (K) Strength MPa", "degC", "MPa"),
    ],
)
def test_staging_requires_unit_tokens_in_order(header, t_unit, unit):
    with pytest.raises(ValueError):
        mil._table(header + "\n32 99\n212 100", header, t_unit, unit, 2)


def test_pdf_staging_retains_original_values_and_cannot_overwrite(
    tmp_path, monkeypatch
):
    pdf = tmp_path / "local.pdf"
    pdf.write_bytes(b"%PDF fixture")
    stage = tmp_path / "stage"
    header = "Temperature (F)  Strength (ksi)"
    text = f"1 2\n{header}\n 70 40\n200 38\nOther section\n300 32"
    monkeypatch.setattr(mil, "_extract_text_from_pdf", lambda raw, page: text)
    kwargs = {
        "revision": "H",
        "material_slug": "bar",
        "material_name": "Test",
        "condition": "test",
        "property_key": "sigma_y",
        "units": "ksi",
        "basis": "unknown",
        "product_form": "bar",
        "direction": "L",
        "page": 42,
        "header": header,
        "temperature_unit": "degF",
        "row_count": 2,
    }
    for changes in (
        {"header": "other"},
        {"material_slug": "other:view"},
        {"condition": "   "},
        {"property_key": "unknown"},
        {"page": 0},
        {"row_count": True},
        {"temperature_unit": "K"},
        {"row_count": 3},
        {"material_slug": "../other"},
        {"units": "kg"},
    ):
        with pytest.raises(ValueError):
            mil.import_mil_hdbk_5_pdf(pdf, stage, **{**kwargs, **changes})
        assert not stage.exists()
    assert mil.import_mil_hdbk_5_pdf(pdf, stage, **kwargs)["status"] == "staged"
    raw = json.loads((stage / "materials/bar.json").read_text())
    src = json.loads((stage / "sources/bar.json").read_text())
    assert raw["active"] is False
    assert src["metadata"]["sha256"] == hashlib.sha256(pdf.read_bytes()).hexdigest()
    assert src["metadata"]["original_temperatures"] == [70, 200]
    model = raw["properties"]["sigma_y"]["model"]
    assert model["temperatures"] == pytest.approx([294.261111, 366.483333])
    assert model["values"] == pytest.approx([275790292, 262000777])
    with pytest.raises(ValueError):
        osl.Material.from_record(raw, {})
    with pytest.raises(ValueError, match="empty"):
        mil.import_mil_hdbk_5_pdf(pdf, stage, **{**kwargs, "property_key": "sigma_uts"})


def test_staging_a_new_citation_hold_revokes_a_cached_result(tmp_path):
    class RestrictedRights:
        def get_redistributions(self, since):
            return {"results": []}

        def get_citation(self, key):
            return {**CITATION, "containsThirdPartyMaterial": True}

    reg = osl.ProviderRegistry({"ntrs": NTRSOpenAPIProvider()})
    mat = reg.material(MID)
    curve = mat.curve("sigma_y")
    assert curve(curve.valid_T_min) > 0
    metadata = sync_ntrs(
        tmp_path,
        since="2026-01-01",
        curated_citation_ids=["20040035594"],
        client=RestrictedRights(),
        registry=reg,
    )
    assert metadata["restricted_citation_ids"] == ["20040035594"]
    with pytest.raises(osl.WithdrawnError):
        curve(curve.valid_T_min)
    with pytest.raises(osl.WithdrawnError):
        mat.sigma_y(curve.valid_T_min)


def test_cli_sync_requests_do_not_activate_staged_sources(
    tmp_path, monkeypatch, capsys
):
    from opensolids.cli.main import main

    monkeypatch.setattr(
        "opensolids.providers.ntrs_openapi.sync.NTRSOpenAPIClient", Client
    )
    stage = tmp_path / "source"
    assert (
        main(
            [
                "sync",
                "ntrs",
                "--since",
                "2026-01-01",
                "--citation-id",
                "20040035594",
                "--output",
                str(stage),
            ]
        )
        == 0
    )
    assert json.loads(capsys.readouterr().out) == json.loads(
        (stage / "manifest.json").read_text()
    )
    assert not (stage / "materials").exists()


def test_handbook_accepts_one_block_with_spacing_but_never_rounds_away_scales():
    header = "Temperature (K)  Strength (MPa)"
    parsed = mil._table(f"{header}\n\n300 125.0\n400 100\n", header, "K", "MPa", 2)
    assert parsed == ([300.0, 400.0], [125.0, 100.0])
