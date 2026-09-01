export default function WaitingState({ message }) {
  return (
    <div className="waiting-state">
      <span className="big-dot" />
      <div>{message}</div>
      <div className="hint">
        Open League of Legends and reach the main menu - this will connect automatically once the client is running.
      </div>
    </div>
  );
}
