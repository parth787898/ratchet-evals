# Contributing

The ratchet applies to this repo too: keep only what the metric proves.

- Bug reports: include the smallest case that fails.
- Pull requests: include a test, and say which metric improves.
- New check types are welcome if they stay dependency-free and readable.
- No feature that needs a paid API key, a GPU, or a large dependency.
  Small enough to read end to end is the whole point.

Run tests before submitting:

```bash
python -m unittest discover -s tests -v
```
