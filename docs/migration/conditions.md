# Move a calculation from 0.8 to fixed conditions

[Python guide](../profiles.md) · [Audit](../decisions/condition_plan.md) · [All 27 historical profiles](profile-audit-0.8.0.csv) · [Source switches](transitions-0.8.0.csv)

**Start with the selection.** Calls such as `m.k(T)`, `m.cp(T)`, `m.estimate(key, T)` and `m.sweep(key, temperatures)` continue to work. A broad name can now raise `AmbiguousMaterialError`. Temperature support can shrink because the material stays fixed. Old applications that catch `KeyError` should handle ambiguity explicitly before treating a result as missing.

## Find the previous inputs

[Download the full mapping](condition-map-0.8.0.csv) to match a saved profile name and series number. Of 270 old series, 254 have one owner, 13 split across owners and three have no replacement. A vertical bar separates alternative IDs. The previous source and property key stay visible even for retired data.

```python
import opensolids as osl

history = osl.migration("CuCrZr AM")
for row in history["inputs"]:
    if row["key"] == "k":
        print(row["source"], row["was_proxy"], row["condition_ids"])

part = osl.get("obs:lt-cucrzr-lpbf-da")
print(part.check_coverage((77, 300), ["k"])["properties"]["k"]["missing_K"])
```

Each entry describes the owner of an old series. `key` is the historical name. `current_key` reports the current property name, or `None` if no matching series is retained. The three pooled BAM densities are unmapped. Use the [bar-specific values](../studies.md#bam-resonance-bars) for the selected specimen at 24 °C. The 18 hot modulus readings on `St_C_3` have a new review hold. The IN718 handbook fits use `E_unspecified` and `nu_unspecified`. The Hayward 316L and Special Metals 625 ratios are `nu_dynamic`. Dao’s T6511 compression modulus is `E_compression`. Aurubis PNA 372, Outokumpu Supra and INCO 2980 use `E_unspecified`. INCO 2978 uses `nu_unspecified`. These sources do not establish a static test method. A `split` means the historical input spanned several conditions. Choose the actual build or treatment using the original calculation records. A recipe's former default is insufficient evidence for choosing a replacement.

| Previous selector | Select explicitly | Scope |
| --- | --- | --- |
| `CuCrZr AM` | `obs:lt-cucrzr-lpbf-da` | Kim direct-aged LPBF, conductivity 8–293 K. The 293.01 and 293.15 K queries now fail for this ID. |
| `AlSi10Mg AM` | `ref:alsi10mg-lpbf-sr-0deg` | Lehmhus stress-relieved tensile bars in one orientation. No conductivity or Poisson ratio on these bars. |
| `IN718 LPBF aged` | `obs:in718-lpbf-aged-weiss` | Weiss thermal series only. Other aging cycles require their own ID. |
| `IN718 as-deposited` | `ref:in718-lpbf-as-deposited` | Alias retained. Separate specimens from the same paper, bounded by its tables. |
| `6061 AM` | `osl.conditions("6061", process="AM")` | No borrowing from T6 or T6511 and no change to RAM2. |
| `6061-T6` | `ref:al-6061-t6` or `study:hydro19-6061-t6` | Unspecified-route NIST fits and a supplier extrusion record have different support. |
| `GRCop-42 AM` | `ref:grcop-42-lpbf-ht-k` or `ref:grcop-42-1-lpbf-bhandari` | Separate campaigns. A numerical sweep cannot join the cold and warm tables. |

## Recheck the solver

1. Log the selected `.id`, `.identity.as_dict()` and `.revision`. `profiles()` returns numerical condition IDs. `conditions()` also includes records that cannot support a numerical calculation.
2. Call `check_coverage` over the full range. Check loading, geometry, orientation, uncertainty, phase changes and service exposure independently.
3. Keep `nominal(key)` for reports without a numerical temperature. The former 293.15–303.15 K ambient window has been removed. A temperature default does not change the source limits.
4. For a sensitivity analysis with multiple inputs, declare a [new experimental composite](../solver.md#custom-inputs). It cannot change sources as a function of temperature.
5. Compare against the saved historical run. Differences are expected at former fallbacks, pooled specimens and unlocated reports. Keep both snapshots.

The separate `material`, `evaluate`, `observations` and reference `coverage` APIs retain their roles. The installation receipt now has `profiles` for numerical condition IDs, `conditions` for all current identities and `historical_profiles` for the private recipe verification.

## Reproduce an older simulation

Use an isolated environment, the original locked dependencies, [OpenSolids 0.8.0 on PyPI](https://pypi.org/project/opensolids/0.8.0/) and the original queries. [The 0.8.0 source](https://github.com/mind874/OpenSolids/tree/v0.8.0) preserves the selector. The [archived profile index](profiles-0.8.0.json) is byte-for-byte the old file. Its contents include historical proxies and assumptions and are excluded from the current resolver.

```sh
python -m venv .venv-080
.venv-080/bin/python -m pip install "opensolids==0.8.0"
```

The POSIX command above creates a separate environment. On Windows use `.venv-080\Scripts\python.exe`. Verify the original wheel and index against the SHA-256 values returned by `migration()`. The JSON index alone cannot replay the old selector or all published formulas. For 0.9 runs keep the original package and the output of `m.snapshot()` together. See [earlier reference changes](README.md).
