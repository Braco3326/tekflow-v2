# {{PROJECT}} check station

A local page where the owner judges finished work, one stage at a time. Nothing here is public.

## How the owner uses it
1. From the project root run `node {{CONTROL_DIR}}/check-station/server.mjs` and open the address it prints (http://127.0.0.1:5320 by default). If it says the port is already in use, the station is probably already open; or start it with `--port 5321`.
2. Pick an item. Open what it says to look at. For each stage choose **OK**, **Change** (with a note) or **Not sure**. Save.
3. `TO-DO.md` is rebuilt after every save: the builder's work list, oldest first, plus the standing criteria.
4. When finished, write **[Checked]** to the Master. The Master reads every verdict, sends the validated list to the area's owner, and turns general lessons into standing criteria (`criteria.json`).

## Safety
The page answers only on 127.0.0.1 / localhost (other host names are refused, so another website cannot reach it through DNS tricks). Each start makes a random token written into the page; saving needs that token, JSON, and no foreign origin. Nothing is sent anywhere.

## Files
| File | What |
|---|---|
| `items.json` | what waits for a check (written by the builder or the Master). Only items listed here can be judged; their label comes from here |
| `config.json` | the stages and the port |
| `verdicts/<id>.json` | one file per item; a new check makes round 2, 3… with the earlier rounds in `history` |
| `TO-DO.md` | rebuilt summary; `node {{CONTROL_DIR}}/check-station/server.mjs --summary` rebuilds it by hand. The owner's notes appear there as quoted plain text (one line each, no formatting, capped) |
| `criteria.json` | standing criteria from the owner's lessons |
