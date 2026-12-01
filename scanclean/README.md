# scanclean

Flatten lighting, whiten paper, quantize colors, shrink scanned PDFs.

```bash
uv sync
uv run scanclean -d 150 -c 8 *.pdf          # -> small/*.pdf
uv run scanclean --png -d 150 -c 8 *.pdf    # -> small/<name>/01.png ...
```

Tuning: `-w` up if faint pencil vanishes, down if background stays gray; `-b` up if ink looks washed out; `-c` up if colors look muddy.

Install globally: `uv tool install .`
