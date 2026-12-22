# Time Tracking Integration

I already had my hours in Toggl Track. When I sat down to enter them in Targetprocess, I was looking up the same work items I'd just spent the day working on. I learned Python to get out of doing that twice.

The rule I cared about most was what happened when the script couldn't place an entry. If it skipped one and submitted the rest, I'd have to remember to come back for it. I wanted the whole day held until I could account for every timer.

[![A review of eight hours in Toggl with one unmatched timer and five hours already recorded in Targetprocess.](screenshots/review.png)](screenshots/review.png)

## Try the day that wouldn't transfer

The [sample day](example_day.py) has nine timers and four existing records. The browser runs locally with **fictional data only**. There's no sign-in, API key or connection to either service. All changes stay in memory.

With Python 3.12 in a virtual environment and Node.js 22.12 or newer, run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
npm --prefix frontend ci --ignore-scripts
npm --prefix frontend run build
python server.py
```

Open the local address printed in the terminal. Press Ctrl+C to stop the demo.

1. **Match the missing hour.** Leave **Schedule handoff** assigned to #406 and select **Match timer and review**. You should see two new records, two updates and two records that already match.
2. **Check the math.** Open **Venue map** and **Printable schedule**. Three timers cover two review tasks. Counting each timer as a vote would give the first task twice as much of the team meeting. Each distinct task gets 15 minutes instead. [See the breakdown](screenshots/shares.png).
3. **Try an out-of-date approval.** Select **Simulate an outside edit**, then **Apply 4 demo changes**. Someone else has added 15 minutes to the booking calendar. The old review is blocked. Refresh the comparison and check the new amount before you apply it.
4. **Verify the result.** All six records now match, totaling eight hours. [See the result](screenshots/verified.png) or select **Reset demo** to try another mapping.

## From the script to the browser

**[Original Python approach](cli/original.py)**

I wrote the first command-line version myself. I used the work item number when I had one and kept a separate mapping for plain text. The first command below shows why the day is on hold. The second supplies the missing mapping. Both run with the same sample data, and neither sends anything.

```sh
python -m cli
python -m cli --map-handoff
```

**[Workbench review screen](frontend/App.tsx)**

I knew TypeScript from working with Angular. React and FastAPI were new to me. I worked out what I wanted to see before approving a day and leaned heavily on AI to help build the interface and API. The [preview engine](workbench/daily_preview.py) keeps the contributing timers with each proposed record. The [allocation rules](workbench/preview_source_routes.py) handle shared reviews, and the [matching code](workbench/preview_matching.py) accounts for formatting differences in older records.

I used AI to prepare this public version. It includes selected functions from the original script, a reconstruction of the command-line workflow, and a focused browser demo built around the Workbench calculation code. The live clients, company-specific rules, credentials and private history are excluded. [How this example handles approvals](DEMO.md) explains what is simulated and where the guarantees end.

## Run the tests

```sh
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests
```

Start with the [day walkthrough](tests/test_walkthrough.py), [shared review cases](tests/test_code_review_sessions.py) or [local API checks](tests/test_server.py). The Python tests run without service accounts or a built frontend.
