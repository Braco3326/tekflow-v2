# {{PROJECT}} check station

A local page where the owner judges finished work, one stage at a time. Nothing here is public.

## How the owner uses it
1. Run `node check-station/server.mjs` from the project root (control folder) and open http://127.0.0.1:5320.
2. Pick an item. Open what it says to look at. For each stage choose **OK**, **Change** (with a note) or **Not sure**. Save.
3. `TO-DO.md` is rebuilt after every save: the builder's work list, oldest first, plus the standing criteria.
4. When finished, write **[Checked]** to the Master. The Master reads every verdict, sends the validated list to the area's owner, and turns general lessons into standing criteria (`criteria.json`).

## Files
| File | What |
|---|---|
| `items.json` | what waits for a check (written by the builder or the Master) |
| `config.json` | the stages and the port |
| `verdicts/<id>.json` | one file per item; a new check makes round 2, 3… with the earlier rounds in `history` |
| `TO-DO.md` | rebuilt summary; `node server.mjs --summary` rebuilds it by hand |
| `criteria.json` | standing criteria from the owner's lessons |
