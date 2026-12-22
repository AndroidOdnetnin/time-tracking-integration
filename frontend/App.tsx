import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { formatSeconds } from "./formatSeconds";
import "./style.css";

type Action = "create" | "update" | "match";
type Row = {
  item: number;
  name: string;
  kind: string;
  action: Action;
  stored_hours: string | null;
  expected_hours: string;
  contributors: { entry_id: number; allocated_seconds: string; source?: string }[];
};
type Day = {
  version: number;
  date: string;
  trackedSeconds: number;
  pendingSeconds: number;
  stored: string;
  expected: string;
  mapping: number | null;
  choices: { id: number; name: string }[];
  timers: { id: number; name: string; seconds: number }[];
  rows: Row[];
  review: string | null;
  edited: boolean;
  verified: number;
};
type Command = { action: "reset" | "preview" }
  | { action: "map"; version: number; item: number }
  | { action: "apply" | "edit"; review: string };

const key = document.querySelector<HTMLMetaElement>('meta[name="demo-key"]')!.content;
const labels = { create: "New", update: "Update", match: "Matched" };

async function send(cmd: Command): Promise<Day | { edited: true }> {
  const resp = await fetch("/api/day", {
    method: "POST", credentials: "omit", redirect: "error",
    headers: { "Content-Type": "application/json", "X-Demo-Key": key },
    body: JSON.stringify(cmd),
  });
  if (!resp.ok) {
    if (resp.status === 409) throw new Error((await resp.json()).error);
    throw new Error("Couldn't load the sample. Reload the page and try again.");
  }
  return resp.json();
}

function duration(seconds: number) {
  const h = Math.floor(seconds / 3600);
  const m = Math.round((seconds % 3600) / 60);
  return (h ? h + "h " : "") + String(m).padStart(h ? 2 : 1, "0") + "m";
}

function Item({ row, day }: { row: Row; day: Day }) {
  const [open, setOpen] = useState(false);
  return <li>
    <button className="row" aria-expanded={open} onClick={() => setOpen(!open)}>
      <span className="task">
        <span className="chevron" aria-hidden="true">{open ? "−" : "+"}</span>
        <span><strong>{row.name}</strong><small>#{row.item} · {row.kind}</small></span>
      </span>
      <span><span className="sr">Stored hours </span>{row.stored_hours ?? "—"}</span>
      <strong><span className="sr">Proposed hours </span>{row.expected_hours}</strong>
      <span><span className={"pill " + row.action}>{labels[row.action]}</span></span>
    </button>
    {open && <section className="timers">
      <b>Contributing timers</b>
      {row.contributors.map(c => {
        const timer = day.timers.find(t => t.id === c.entry_id)!;
        return <div className="pair" key={c.entry_id}>
          <span>{timer.name}{c.source && " · share of " + duration(timer.seconds)}</span>
          <span>{formatSeconds(c.allocated_seconds)} s</span>
        </div>;
      })}
      {row.contributors.some(c => c.source === "Code Review Session") &&
        <p>The 30-minute review is split by distinct task. Two timers for one task still earn one share.</p>}
    </section>}
  </li>;
}

function App() {
  const [day, setDay] = useState<Day>();
  const [choice, setChoice] = useState(406);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [outside, setOutside] = useState(false);

  async function submit(cmd: Command) {
    setBusy(true);
    setError("");
    try {
      const data = await send(cmd);
      if ("rows" in data) {
        setDay(data);
        setOutside(false);
        setChoice(data.mapping ?? data.choices[0].id);
      } else {
        setOutside(true);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reload the sample to continue.");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => { void submit({ action: "preview" }); }, []);
  if (!day) return <main aria-live="polite">{error || "Loading the sample day…"}</main>;

  const pending = day.pendingSeconds > 0;
  const done = day.verified > 0;
  const added = day.rows.filter(row => row.action === "create").length;
  const updated = day.rows.filter(row => row.action === "update").length;
  const count = added + updated;
  const date = new Date(day.date + "T12:00:00").toLocaleDateString("en-US",
    { weekday: "long", month: "long", day: "numeric", year: "numeric" });

  return <>
    <header><div className="wrap pair">
      <div className="brand">
        <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true">
          <rect width="32" height="32" rx="9" fill="#10685f" />
          <circle cx="16" cy="16" r="10" stroke="white" strokeWidth="1.8"/>
          <path d="M16 10v6l4 3" stroke="white" strokeLinecap="round" strokeWidth="2"/>
        </svg>
        Time Workbench
      </div>
      <button className="reset" disabled={busy} onClick={() => submit({action:"reset"})}>↻ &nbsp; Reset demo</button>
    </div></header>
    <main className="wrap">
      <div className="heading pair">
        <div><h1>Daily time review</h1><p>{date}</p></div>
        <span className="local">Fictional data · Local only</span>
      </div>
      <section className="stats" aria-label="Time totals">
        <div><b>Tracked in Toggl</b><strong>{duration(day.trackedSeconds)}</strong>
          <small>{day.timers.length} completed timers</small></div>
        <div><b>Stored in Targetprocess</b><strong>{duration(Number(day.stored) * 3600)}</strong>
          <small>{day.rows.length - added} sample records</small></div>
        <div className={pending ? "hold" : "clear"}>
          <b>{pending ? "Unassigned" : done ? "Verified" : "Proposed total"}</b>
          <strong>{duration(pending ? day.pendingSeconds : Number(day.expected) * 3600)}</strong>
          <small>{pending ? "1 timer needs a destination" : done ? "No outstanding changes" : "All timers accounted for"}</small>
        </div>
      </section>
      <div className="work">
        <section className="sheet">
          <div className="sheetTitle">
            <h2>Record comparison</h2>
            <p>Hours are shown in decimals. Select a row to see the timers behind it.</p>
          </div>
          <div className="row heads"><span>Work item</span><span>Stored</span><span>Proposed</span><span>Status</span></div>
          <ul>{day.rows.map(row => <Item key={row.item} row={row} day={day}/>)}</ul>
        </section>
        <aside aria-live="polite" aria-busy={busy}>
          <section className="review">
            <div className={"signal " + (error || outside || pending ? "hold" : "clear")}>
              {error ? "Review expired" : outside ? "Outside edit simulated" : pending ? "Day on hold" : done ? "Verified" : "Ready for review"}
            </div>
            {error ? <>
              <h2>Review the day again</h2><p>{error}</p>
              <button className="primary" disabled={busy} onClick={()=>submit({action:"preview"})}>Refresh comparison</button>
            </> : pending ? <>
              <h2>One unmatched timer</h2>
              <p>The whole day stays on hold until every timer has a destination.</p>
              <div className="entry pair"><strong>Schedule handoff</strong><span>1h 00m</span></div>
              <label htmlFor="target">Match to a work item</label>
              <select id="target" value={choice} disabled={busy} onChange={e => setChoice(Number(e.target.value))}>
                {day.choices.map(x => <option key={x.id} value={x.id}>#{x.id} · {x.name}</option>)}
              </select>
              <button className="primary" disabled={busy} onClick={()=>submit({action:"map",version:day.version,item:choice})}>Match timer and review</button>
            </> : done ? <>
              <h2>All {day.rows.length} records match</h2>
              <p>Rechecked {day.verified} changes against the sample records. No time was sent to either service.</p>
              <button className="primary" disabled={busy} onClick={()=>submit({action:"reset"})}>Try another review</button>
            </> : <>
              <h2>{count} proposed changes</h2>
              <p>{added} new {added === 1 ? "record" : "records"} and {updated} updates. Matched records stay as they are.</p>
              {outside && <p className="notice">Another editor changed the calendar hours. Try applying this older review.</p>}
              <button className="primary" disabled={busy || !day.review}
                onClick={()=>submit({action:"apply", review:day.review!})}>Apply {count} demo changes</button>
              {!day.edited && !outside && <button className="secondary" disabled={busy || !day.review}
                onClick={()=>submit({action:"edit", review:day.review!})}>Simulate an outside edit</button>}
            </>}
          </section>
          <section className="hint"><h3>Why two equal shares?</h3>
            <p>Open <b>Venue map</b> and <b>Printable schedule</b>. Three timers cover two tasks, so each task gets 15 minutes of the team review.</p></section>
        </aside>
      </div>
      <footer>This demo uses memory only. Stop the local server to discard the sample day.</footer>
    </main>
  </>;
}

createRoot(document.getElementById("root")!).render(<App/>);
