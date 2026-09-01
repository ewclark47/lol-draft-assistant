export default function PickSuggestions({ suggestions }) {
  if (!suggestions || suggestions.length === 0) return null;
  const maxScore = Math.max(...suggestions.map((s) => s.score), 1);

  return (
    <div className="panel">
      <div className="panel-header attention">Your turn - pick suggestions</div>
      <div className="suggestion-list">
        {suggestions.map((s, i) => (
          <div key={s.champion} className={`suggestion-row ${i === 0 ? "top-pick" : ""}`}>
            <div className="suggestion-rank">{i + 1}</div>
            <div className="suggestion-main">
              <div className="champ-name">{s.champion}</div>
              {s.reasons.length > 0 && (
                <ul className="suggestion-reasons">
                  {s.reasons.map((r, j) => (
                    <li key={j}>{r}</li>
                  ))}
                </ul>
              )}
            </div>
            <div className="score-wrap">
              <span className="score-value">{s.score.toFixed(1)}</span>
              <span className="score-bar-track">
                <span
                  className="score-bar-fill"
                  style={{ width: `${Math.max(0, Math.min(100, (s.score / maxScore) * 100))}%` }}
                />
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
