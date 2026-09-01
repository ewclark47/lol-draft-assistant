const TEAM_SIZE = 5;

function PickSlots({ picks, emptyLabel }) {
  const slots = Array.from({ length: TEAM_SIZE }, (_, i) => picks[i] || null);
  return (
    <>
      {slots.map((name, i) => (
        <div key={i} className={`pick-slot ${name ? "filled" : "empty"}`}>
          <span className="slot-index">{i + 1}</span>
          <span>{name || emptyLabel}</span>
        </div>
      ))}
    </>
  );
}

function CompBadges({ profile }) {
  if (!profile || profile.total === 0) {
    return <div className="comp-badges"><span className="badge">No picks locked yet</span></div>;
  }
  const dmgImbalanced =
    (profile.ad_count === 0 && profile.ap_count > 0) ||
    (profile.ap_count === 0 && profile.ad_count > 0 && profile.total >= 2);
  const noFrontline = profile.total >= 2 && profile.frontline_count === 0;
  const noEngage = profile.total >= 3 && profile.engage_count === 0;

  return (
    <div className="comp-badges">
      <span className={`badge ${dmgImbalanced ? "warn" : ""}`}>
        {profile.ad_count} AD / {profile.ap_count} AP
        {profile.hybrid_or_true_count > 0 ? ` / ${profile.hybrid_or_true_count} hybrid` : ""}
      </span>
      <span className={`badge ${noFrontline ? "warn" : ""}`}>{profile.frontline_count} frontline</span>
      <span className={`badge ${noEngage ? "warn" : ""}`}>{profile.engage_count} engage</span>
      <span className="badge">{profile.peel_count} peel</span>
    </div>
  );
}

export default function TeamComparison({ draftState, compSummary }) {
  if (!draftState) return null;
  const { ally_picks: allyPicks = [], enemy_picks: enemyPicks = [], all_bans: bans = [] } = draftState;

  return (
    <div>
      <div className="team-comparison">
        <div className="team-column ally">
          <div className="team-label">Your team</div>
          <PickSlots picks={allyPicks} emptyLabel="-" />
          <CompBadges profile={compSummary?.ally} />
        </div>
        <div className="team-column enemy">
          <div className="team-label">Enemy team</div>
          <PickSlots picks={enemyPicks} emptyLabel="hidden until locked" />
          <CompBadges profile={compSummary?.enemy} />
        </div>
      </div>
      {bans.length > 0 && (
        <div className="bans-row">
          Banned: <span>{bans.join(", ")}</span>
        </div>
      )}
    </div>
  );
}
