import { useEffect, useState } from "react";
import StatusBar from "./components/StatusBar.jsx";
import TeamComparison from "./components/TeamComparison.jsx";
import PickSuggestions from "./components/PickSuggestions.jsx";
import BuildAdvice from "./components/BuildAdvice.jsx";
import WaitingState from "./components/WaitingState.jsx";

const API_BASE = "http://127.0.0.1:8756";
const POLL_MS = 1000;

const ACTIVE_PHASES = new Set(["ChampSelect", "GameStart", "InProgress"]);

export default function App() {
  const [snapshot, setSnapshot] = useState(null);
  const [fetchError, setFetchError] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function poll() {
      try {
        const res = await fetch(`${API_BASE}/api/status`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (!cancelled) {
          setSnapshot(data);
          setFetchError(false);
        }
      } catch {
        if (!cancelled) setFetchError(true);
      }
    }

    poll();
    const interval = setInterval(poll, POLL_MS);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  if (fetchError && !snapshot) {
    return (
      <div className="app-shell">
        <StatusBar connected={false} phase="None" statusMessage="Can't reach the backend" />
        <div className="app-body">
          <WaitingState message="Can't reach the local backend. Make sure the assistant is running." />
        </div>
      </div>
    );
  }

  if (!snapshot) {
    return (
      <div className="app-shell">
        <StatusBar connected={false} phase="None" statusMessage="Starting up..." />
        <div className="app-body">
          <WaitingState message="Starting up..." />
        </div>
      </div>
    );
  }

  const {
    connected,
    phase,
    status_message: statusMessage,
    draft_state: draftState,
    suggestions,
    build_advice: buildAdvice,
    comp_summary: compSummary,
  } = snapshot;
  const role = draftState?.your_assigned_role;
  const showDraftView = connected && ACTIVE_PHASES.has(phase) && draftState;

  return (
    <div className="app-shell">
      <StatusBar connected={connected} phase={phase} statusMessage={statusMessage} role={role} />
      <div className="app-body">
        {!showDraftView && <WaitingState message={statusMessage} />}

        {showDraftView && (
          <>
            <TeamComparison draftState={draftState} compSummary={compSummary} />
            {phase === "ChampSelect" && <PickSuggestions suggestions={suggestions} />}
            {(phase === "GameStart" || phase === "InProgress") && <BuildAdvice advice={buildAdvice} />}
          </>
        )}
      </div>
    </div>
  );
}
