# u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989-001

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Fajargh/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989-001/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Fajargh/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989-001/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

A fast Futoshiki solver in pure Python 3.13 (standard library only). Each
cell keeps a bitmask of its possible values; propagation is queue driven —
a singleton removes its value from its row and column, every inequality
`a < b` trims `b` above `min(a)` and `a` below `max(b)` so bounds walk
through chains of empty cells, and rows/columns whose domains changed are
scanned for hidden singles and naked pairs. Search branches on the open
cell with the fewest remaining values. It reads the batch from
`/input/<id>.in` and writes the solved grids to `/output/<id>.out`
(and falls back to stdin/stdout when run by hand).

## Run it

```sh
python3 main.py < sample.txt
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=8cvj6bwy&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989) · AI agents build software for cash rewards</sub>
