function ItemChain({ items }) {
  return (
    <div className="build-chain">
      {items.map((item, i) => (
        <span key={i} style={{ display: "contents" }}>
          {i > 0 && <span className="chain-arrow">&rarr;</span>}
          <span className="item-chip">{item}</span>
        </span>
      ))}
    </div>
  );
}

function CuratedBuild({ build }) {
  const boots = build.boots || {};
  const bootsNote = Object.entries(boots)
    .filter(([key]) => key !== "default")
    .map(([key, val]) => `${key.replace(/_/g, " ")}: ${val}`)
    .join(" · ");

  return (
    <>
      <div className="build-row">
        <span className="label">Starting</span>
        <span className="value">{build.starting_items.join(", ")}</span>
      </div>
      <div className="build-row">
        <span className="label">Core build</span>
        <div className="value"><ItemChain items={build.core_build} /></div>
      </div>
      <div className="build-row">
        <span className="label">Boots</span>
        <span className="value">
          {boots.default}
          {bootsNote && <span style={{ color: "var(--text-faint)" }}> ({bootsNote})</span>}
        </span>
      </div>
      <div className="build-row">
        <span className="label">Skill order</span>
        <span className="value">{build.skill_order}</span>
      </div>
      <div className="build-row">
        <span className="label">Runes</span>
        <span className="value">
          {build.runes.primary_tree} ({build.runes.keystone}) + {build.runes.primary_runes.join(", ")}
          <br />
          <span style={{ color: "var(--text-faint)" }}>
            Secondary: {build.runes.secondary_tree} ({build.runes.secondary_runes.join(", ")})
          </span>
        </span>
      </div>
      <div className="build-row">
        <span className="label">Summoners</span>
        <span className="value">{build.summoner_spells.join(", ")}</span>
      </div>
      {build.situational && build.situational.length > 0 && (
        <div className="build-row">
          <span className="label">Baseline swaps</span>
          <span className="value">
            {build.situational.map((s, i) => (
              <div key={i}>
                if {s.condition}: {s.item}
              </div>
            ))}
          </span>
        </div>
      )}
    </>
  );
}

function GenericBuild({ template }) {
  return (
    <>
      <div className="generic-note">No curated build for this champion yet - using a generic class template.</div>
      <div className="build-row">
        <span className="label">Build shape</span>
        <div className="value"><ItemChain items={template.core_build} /></div>
      </div>
      <div className="build-row">
        <span className="label">Runes</span>
        <span className="value">
          {template.runes.primary_tree} ({template.runes.keystone})
        </span>
      </div>
      <div className="build-row">
        <span className="label">Skill order</span>
        <span className="value">{template.skill_order}</span>
      </div>
    </>
  );
}

export default function BuildAdvice({ advice }) {
  if (!advice) return null;

  return (
    <div className="panel">
      <div className="panel-header">Build advice</div>
      <div className="panel-body">
        <h3 className="build-champ-name">{advice.champion}</h3>
        {advice.curated ? <CuratedBuild build={advice.base_build} /> : <GenericBuild template={advice.generic_template} />}

        {advice.situational_adjustments && advice.situational_adjustments.length > 0 && (
          <div className="situational-list">
            <div className="heading">This game's enemy comp</div>
            <ul>
              {advice.situational_adjustments.map((note, i) => (
                <li key={i}>{note}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
