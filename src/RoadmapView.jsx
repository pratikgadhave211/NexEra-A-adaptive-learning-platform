import { useEffect, useState } from 'react'
import { TOPICS } from './topics.js'

const OFFSETS = [-120, 120, -110, 110]

function buildFallbackRoadmap(courseId, completedIds) {
  const done = new Set(completedIds)
  let foundCurrent = false
  return {
    courseId,
    version: 1,
    suggestedPath: 'project_first',
    changeSummary: 'Roadmap v1: Click any milestone along your path to start learning.',
    phases: [],
    nodes: TOPICS.map((t, i) => {
      const status = done.has(t.id) ? 'completed' : !foundCurrent ? ((foundCurrent = true), 'current') : 'upcoming'
      return {
        id: `node-${t.id}`,
        step: i + 1,
        topicId: t.id,
        phaseId: t.phaseId || 'phase-0',
        title: t.title,
        shortTitle: t.shortTitle,
        layer: t.layer,
        duration: t.duration,
        version: 1,
        status,
        reason: 'Core milestone on your learning path.',
      }
    }),
    skippedNodes: [],
  }
}

function CandyPhasePath({ nodes, onSelectTopic }) {
  const rowHeight = 140
  const svgHeight = Math.max(160, nodes.length * rowHeight)
  const centerX = 260

  const pathD = nodes
    .map((_, i) => {
      const x = centerX + OFFSETS[i % OFFSETS.length]
      const y = i * rowHeight + 56
      if (i === 0) return `M ${x} ${y}`
      const prevX = centerX + OFFSETS[(i - 1) % OFFSETS.length]
      const prevY = (i - 1) * rowHeight + 56
      const midY = (prevY + y) / 2
      return `C ${prevX} ${midY}, ${x} ${midY}, ${x} ${y}`
    })
    .join(' ')

  return (
    <div className="candy-map" style={{ height: `${svgHeight}px` }}>
      <svg
        className="candy-svg"
        viewBox={`0 0 520 ${svgHeight}`}
        preserveAspectRatio="xMidYMin meet"
        aria-hidden="true"
      >
        <path d={pathD} className="candy-trail-bg" />
        <path d={pathD} className="candy-trail-dash" />
      </svg>

      {nodes.map((node, idx) => {
        const offsetX = OFFSETS[idx % OFFSETS.length]
        const topY = idx * rowHeight + 16
        const isLeft = offsetX < 0
        const badgeText =
          node.status === 'completed'
            ? 'Completed ✓'
            : node.status === 'current'
              ? 'Start Level'
              : node.status === 'repair'
                ? 'Quick-Fix'
                : node.status === 'bonus'
                  ? 'Optional L4'
                  : 'Upcoming'
        const circleLabel =
          node.status === 'completed'
            ? '✓'
            : node.status === 'repair'
              ? '🔧'
              : node.status === 'bonus'
                ? '★'
                : node.step

        return (
          <div
            key={node.id}
            className={`candy-node-row ${isLeft ? 'is-left' : 'is-right'}`}
            style={{
              top: `${topY}px`,
              left: `calc(50% + ${offsetX}px)`,
            }}
          >
            <button
              type="button"
              className={`candy-circle status-${node.status}`}
              onClick={() => onSelectTopic(node.topicId)}
              aria-label={`Level ${node.step}: ${node.title}`}
            >
              <span className="candy-step">{circleLabel}</span>
            </button>

            <button
              type="button"
              className={`candy-card status-${node.status}`}
              onClick={() => onSelectTopic(node.topicId)}
            >
              <div className="candy-card-top">
                <span className={`layer-chip layer-${node.layer}`}>{node.layer}</span>
                <span className="duration-label">{node.duration}</span>
                <span className={`candy-status-tag status-${node.status}`}>{badgeText}</span>
              </div>
              <strong className="candy-card-title">{node.shortTitle}</strong>
              <span className="candy-card-sub">{node.title}</span>
            </button>
          </div>
        )
      })}
    </div>
  )
}

export function RoadmapView({
  courseId,
  completedIds = [],
  refreshKey = 0,
  onBackToCourses,
  onSelectTopic,
  onStartCourseTest,
}) {
  const [roadmap, setRoadmap] = useState(() => buildFallbackRoadmap(courseId, completedIds))

  const loadRoadmap = () => {
    const query = completedIds.length ? `?completed=${encodeURIComponent(completedIds.join(','))}` : ''
    fetch(`/api/nexera/roadmap/${courseId}${query}`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (Array.isArray(data?.nodes) && data.nodes.length > 0) {
          setRoadmap(data)
        }
      })
      .catch(() => {
        setRoadmap(buildFallbackRoadmap(courseId, completedIds))
      })
  }

  useEffect(() => {
    loadRoadmap()
  }, [courseId, completedIds, refreshKey])

  const handleReset = async () => {
    await fetch(`/api/nexera/reset/${courseId}`, { method: 'POST' }).catch(() => {})
    loadRoadmap()
  }

  const nodes = roadmap.nodes || []
  const phases = Array.isArray(roadmap.phases) ? roadmap.phases : []
  const coreCount = nodes.filter((n) => n.isCore !== false).length

  return (
    <main className="panel roadmap-page" aria-label="Course learning roadmap">
      <header className="roadmap-header">
        <div>
          <div className="info-eyebrow">
            <button type="button" className="feedback-pill" onClick={onBackToCourses}>
              ← Courses
            </button>
            <span className="adapted-pill">Roadmap v{roadmap.version}</span>
            <span className="track-pill">
              {phases.length > 0 ? `${phases.length} Phases · ${coreCount} Levels` : `Path: ${roadmap.suggestedPath}`}
            </span>
          </div>
          <h1 className="topic-heading">Agentic AI: Zero to Production</h1>
          <p className="topic-summary">{roadmap.changeSummary}</p>
        </div>

        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          {roadmap.version > 1 && (
            <button type="button" className="feedback-pill" onClick={handleReset}>
              Reset v1
            </button>
          )}
          <button type="button" className="complete-btn" onClick={onStartCourseTest}>
            Full Course Test →
          </button>
        </div>
      </header>

      {roadmap.userDna && (
        <div className="adapted-note-box" style={{ marginTop: '-8px' }}>
          <div className="adapted-note-head">
            <strong>Evolving User DNA (v{roadmap.userDna.dnaVersion || 1})</strong>
            <span className="duration-label">
              {roadmap.userDna.evaluationsCount || 1} evaluation(s)
            </span>
          </div>
          <p className="duration-label" style={{ margin: 0 }}>
            Style: <strong>{roadmap.userDna.learningStyle?.bestFormat}</strong> ·
            Pace: <strong>{roadmap.userDna.mentalAbility?.paceHabit}</strong> ·
            Sureness: <strong>{roadmap.userDna.mentalAbility?.surenessProfile}</strong> ·
            Support: <strong>{roadmap.userDna.mentalAbility?.supportNeed}</strong>
          </p>
          {roadmap.userDna.verdict && (
            <p className="duration-label" style={{ margin: '6px 0 0' }}>
              <strong>Tech:</strong> {roadmap.userDna.verdict.technicalSummary} ·{' '}
              <strong>Mental:</strong> {roadmap.userDna.verdict.mentalSummary} ·{' '}
              <strong>Behavior:</strong> {roadmap.userDna.verdict.behavioralSummary}
            </p>
          )}
        </div>
      )}

      {phases.length > 0 ? (
        <div className="phase-list">
          {phases.map((phase) => {
            const phaseNodes = nodes.filter((n) => (n.phaseId || 'phase-0') === phase.id)
            if (phaseNodes.length === 0) return null
            const phaseDone = phaseNodes.filter((n) => n.status === 'completed').length

            return (
              <section key={phase.id} className="phase-section">
                <div className="phase-banner">
                  <div>
                    <div className="info-eyebrow">
                      <span className="adapted-pill">Phase {phase.number}</span>
                      {phase.skippable && (
                        <span className="track-pill">Skippable for Devs</span>
                      )}
                      <span className="duration-label">
                        {phaseDone} / {phaseNodes.length} done
                      </span>
                    </div>
                    <h2 className="phase-title">{phase.title}</h2>
                    <p className="phase-subtitle">{phase.subtitle}</p>
                  </div>
                  {phase.artifact && (
                    <div className="phase-artifact">
                      <span className="section-kicker">Phase Artifact</span>
                      <p>{phase.artifact}</p>
                    </div>
                  )}
                </div>

                <CandyPhasePath nodes={phaseNodes} onSelectTopic={onSelectTopic} />
              </section>
            )
          })}
        </div>
      ) : (
        <CandyPhasePath nodes={nodes} onSelectTopic={onSelectTopic} />
      )}

      {Array.isArray(roadmap.skippedNodes) && roadmap.skippedNodes.length > 0 && (
        <footer className="roadmap-skipped">
          <span className="section-kicker">Fast-Tracked / Skipped Levels</span>
          <div className="course-tags">
            {roadmap.skippedNodes.map((s) => (
              <button
                key={s.topicId}
                type="button"
                className="feedback-pill"
                onClick={() => onSelectTopic(s.topicId)}
              >
                {s.shortTitle} (Skipped ✓)
              </button>
            ))}
          </div>
        </footer>
      )}
    </main>
  )
}

export default RoadmapView
