# Installing OpenSolids data

Install the root project once in a clean virtual environment. From the repository root, run

```sh
python -m pip install .
python -m pip check
python -m opensolids verify
```

The root distribution owns the Python modules, manifests, notices and data in all four `packages/*/src` trees. The MIL-HDBK-5 manifest has no active materials. Installing another package cannot activate retired records.

## Migrating existing environments

Remove separate data packages from requirements files and regenerate the lockfile. Older installations can have multiple distributions claiming the same files. Uninstalling an old pack can remove a provider from an otherwise current installation. A clean virtual environment avoids that overlap. The verification command also checks legacy distribution metadata, including older installations hidden behind the current wheel.

To repair an existing environment, first remove the old distributions, then reinstall the root project. From the repository root, run

```sh
python -m pip uninstall opensolids-data-curated-public opensolids-data-mil-hdbk-5 opensolids-data-nist-cryo opensolids-data-ntrs-public opensolids
python -m pip install .
python -m pip check
python -m opensolids verify
```

The four legacy project names here now build metadata-only wheels for local compatibility. The release workflow publishes only the root project. If a downstream dependency still requires an old name, supply the matching local compatibility wheel alongside the root wheel. Each requires `opensolids==0.5.0`. Only the root wheel supplies importable files. For development, use an editable install of the root only.

## Check the compatibility packages

With the CI versions of `build` and `hatchling` installed, run

```sh
python tools/compat_packages.py --out .research-work/compat-check
```

This builds a direct wheel, a source archive and a wheel from that archive for each name. It checks exact dependency pins and rejects any wheel file or ownership claim outside the expected distribution metadata. Keep this output separate from the root release artifacts in `dist/`.
