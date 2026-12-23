# Diluted share reconciler

Check a weighted-average share denominator against a dated share schedule, then apply a simple sequential test for dilutive instruments. Useful when an EPS calculation and reported share counts do not quite reconcile.

## Run a reconciliation

```sh
python diluted_share_reconciler.py example.json
```

The ten-day synthetic input starts with 100 shares for five days and ends with 200. It reports:

- Weighted basic shares: 150; basic EPS: 2.
- Option-equivalent incremental shares: 30, included.
- A convertible with higher incremental EPS: excluded.
- Calculated diluted shares: 180; diluted EPS: about 1.67.

Both denominators reconcile with the supplied reports.

## Inputs worth double-checking

The [example file](example.json) uses inclusive dates; intervals must be contiguous without overlap. Supply split-restated ordinary share counts, parent-attributable earnings and already-calculated time-weighted incremental shares and after-tax earnings changes. Each instrument is tested in ascending incremental EPS order and excluded when it does not reduce EPS; during a loss, no dilution is included by this simplified model. Residuals are compared with the supplied tolerance.

This is a reconciliation helper, not an implementation of every [IAS 33](https://www.ifrs.org/issued-standards/list-of-standards/ias-33-earnings-per-share/) requirement. Complex contingencies, treasury-stock computations, continuing-operation control-number tests and retrospective restatements need separate analysis.

Python 3.10+, no dependencies. Output uses decimal strings. `python -m unittest -v`. MIT.
