## Markdown documentation

Do not add, run, or require automated checks of the repository's Markdown documentation, including its formatting, links, contents, and consistency with code. Review documentation changes by reading them. Test executable behavior, including Markdown input or output where the product supports it.

## Verifying MXplain

Edit the project through `mxplain.mp`. The plugin and marketplaces are generated.
Keep the workflow call and `muro_ref` on the same Mukade commit. Before a release
make sure the commit is available upstream. Follow `factory/docs/project-store.md#store-lab`
in that checkout. After intake or harmonization, trace each changed output to
its consumer and check a nearby request that should take a different path.

From this store, set `MURO_ROOT` to the absolute path of `factory/` in that Mukade checkout and `work` to a new temporary directory.

```sh
export MURO_ROOT PYTHONPATH="$MURO_ROOT" MURO_PROJECT="$work/project"
export STORE_PROJECT_SHA256="$(sha256sum "mxplain.mp" | cut -d' ' -f1)"
python -m muro project verify mxplain.mp --build-info
python -m muro project unpack mxplain.mp --out "$MURO_PROJECT"
python -m muro.store_lab "$MURO_PROJECT" --store . --report "$work/lab.json"
```

This replays the carried release. CI also compares a new packaged build and
sets `MURO_BUILD` for store tests. Review `uncovered_intents` and `graph_only`.
Author each intent, repeated step and conditional need. Keep replay, blind
selection, activation and live-host evidence separate.

Keep the factory revision in tools/build_mxplain.py aligned with the workflow. Pass the Mukade checkout root to `tools/build_mxplain.py --mukade-repo`. The builder applies `tools/muro-mxplain.patch` to the pinned factory automatically. Use `--output` with a fresh path for a trial build. Exercise the real offline HTML in .github/store-lab.json and check that the verification ledger names the same file.
