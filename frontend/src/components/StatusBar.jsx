const ROLE_LABELS = {
  top: "Top",
  jungle: "Jungle",
  mid: "Mid",
  middle: "Mid",
  adc: "ADC",
  bottom: "ADC",
  support: "Support",
  utility: "Support",
};

const PHASE_LABELS = {
  None: "Idle",
  Lobby: "In lobby",
  Matchmaking: "Finding match",
  ReadyCheck: "Ready check",
  ChampSelect: "Champ select",
  GameStart: "Game starting",
  InProgress: "In game",
};

export default function StatusBar({ connected, phase, statusMessage, role }) {
  const dotClass = connected ? "connected" : "pending";
  const phaseLabel = PHASE_LABELS[phase] || phase;
  const roleLabel = role ? ROLE_LABELS[role.toLowerCase()] || role : null;

  return (
    <div className="status-bar">
      <span className={`status-dot ${dotClass}`} />
      <span className="status-text">
        {connected ? (
          <>
            <strong>{phaseLabel}</strong> · {statusMessage}
          </>
        ) : (
          statusMessage
        )}
      </span>
      {roleLabel && <span className="status-role">{roleLabel}</span>}
    </div>
  );
}
