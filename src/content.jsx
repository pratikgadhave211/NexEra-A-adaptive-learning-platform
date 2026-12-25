import { useEffect, useState } from 'react'
import { TOPICS as FALLBACK_TOPICS } from './topics.js'

const COURSE_ID = 'agentic-ai-foundations'
const FEEDBACK_OPTIONS = ['Too easy', 'Right', 'Too hard']

export function Content({
  initialTopicId,
  completedIds = [],
  onToggleComplete,
  onBackToRoadmap,
  onStartTopicQuiz,
  refreshKey = 0,
}) {
  const [topics, setTopics] = useState(FALLBACK_TOPICS)
  const [phases, setPhases] = useState([])
  const [activeId, setActiveId] = useState(initialTopicId || FALLBACK_TOPICS[0].id)
  const [startSeconds, setStartSeconds] = useState(0)
  const [feedbackByTopic, setFeedbackByTopic] = useState({})
  const [noteByTopic, setNoteByTopic] = useState({})
  const [noteSaved, setNoteSaved] = useState('')
  const [videoMsg, setVideoMsg] = useState('')
  const [showOriginalByTopic, setShowOriginalByTopic] = useState({})
  const [adapting, setAdapting] = useState(false)
  const [adaptStatus, setAdaptStatus] = useState('')

  const loadTopicsFromApi = async () => {
    try {
      const res = await fetch(`/api/nexera/topics/${COURSE_ID}`)
      if (!res.ok) return
      const data = await res.json()
      if (Array.isArray(data.topics) && data.topics.length > 0) {
        setTopics(data.topics)
      }
      if (Array.isArray(data.phases)) {
        setPhases(data.phases)
      }
      if (data.feedbackByTopic && typeof data.feedbackByTopic === 'object') {
        setFeedbackByTopic(data.feedbackByTopic)
      }
      if (data.noteByTopic && typeof data.noteByTopic === 'object') {
        setNoteByTopic(data.noteByTopic)
      }
    } catch {
      // Keep fallback topics if NexeraAI API is offline
    }
  }

  useEffect(() => {
    if (initialTopicId) setActiveId(initialTopicId)
  }, [initialTopicId])

  useEffect(() => {
    loadTopicsFromApi()
  }, [refreshKey])

  const baseActiveTopic = topics.find((topic) => topic.id === activeId) ?? topics[0]
  const isAdapted = (baseActiveTopic.version ?? 1) > 1
  const showingOriginal = Boolean(showOriginalByTopic[baseActiveTopic.id]) && Boolean(baseActiveTopic.original)
  const activeTopic = showingOriginal ? baseActiveTopic.original : baseActiveTopic
  const isCompleted = completedIds.includes(baseActiveTopic.id)
  const selectedFeedback = feedbackByTopic[baseActiveTopic.id] ?? null
  const currentNote = noteByTopic[baseActiveTopic.id] ?? ''
  const aiVideo = !showingOriginal ? baseActiveTopic.recommendedVideo : null
  const activeVideo = aiVideo || activeTopic.video
  const smartVideoSeconds =
    !showingOriginal && !aiVideo && typeof baseActiveTopic.recommendedVideoSeconds === 'number'
      ? baseActiveTopic.recommendedVideoSeconds
      : null

  useEffect(() => {
    setStartSeconds(smartVideoSeconds ?? 0)
    setVideoMsg('')
  }, [baseActiveTopic.id, activeVideo.id, smartVideoSeconds])

  const handleSelectTopic = (topicId) => {
    setActiveId(topicId)
  }

  const handleFeedback = async (value) => {
    const nextValue = feedbackByTopic[baseActiveTopic.id] === value ? null : value
    setFeedbackByTopic((prev) => ({
      ...prev,
      [baseActiveTopic.id]: nextValue,
    }))

    try {
      await fetch('/api/nexera/feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          courseId: COURSE_ID,
          topicId: baseActiveTopic.id,
          feedback: nextValue,
          note: currentNote,
        }),
      })
    } catch {
      // Non-blocking feedback save
    }
  }

  const handleSaveNote = async () => {
    setNoteSaved('')
    try {
      const res = await fetch('/api/nexera/feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          courseId: COURSE_ID,
          topicId: baseActiveTopic.id,
          feedback: selectedFeedback,
          note: currentNote,
        }),
      })
      if (res.ok) setNoteSaved('Note saved ✓')
    } catch {
      // Non-blocking note save
    }
  }

  const handleResetAdapted = async () => {
    setAdapting(true)
    setAdaptStatus('')
    try {
      const res = await fetch(`/api/nexera/reset/${COURSE_ID}`, { method: 'POST' })
      if (res.ok) {
        const data = await res.json()
        if (Array.isArray(data.topics)) {
          setTopics(data.topics)
        }
        setShowOriginalByTopic({})
        setAdaptStatus('Reset to original v1 content.')
      }
    } finally {
      setAdapting(false)
    }
  }

  const handleVideoFeedback = async (helpful) => {
    setVideoMsg('')
    try {
      const res = await fetch('/api/nexera/video-feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          courseId: COURSE_ID,
          topicId: baseActiveTopic.id,
          videoId: activeVideo.id,
          helpful,
        }),
      })
      if (!res.ok) return
      const data = await res.json()
      if (Array.isArray(data.topics)) setTopics(data.topics)
      setVideoMsg(helpful ? 'Marked helpful ✓' : data.swapped ? 'Swapped to next best video ✓' : 'Feedback saved ✓')
    } catch {
      // Non-blocking video feedback
    }
  }

  const embedSrc = `https://www.youtube.com/embed/${activeVideo.id}?rel=0&start=${startSeconds}`
  const watchUrl = `https://www.youtube.com/watch?v=${activeVideo.id}&t=${startSeconds}s`

  const activePhaseId = baseActiveTopic.phaseId || null
  const phaseTopics = activePhaseId
    ? topics.filter((topic) => (topic.phaseId || 'phase-0') === activePhaseId)
    : topics

  const handleSelectPhase = (phaseId) => {
    const firstInPhase = topics.find((t) => (t.phaseId || 'phase-0') === phaseId)
    if (firstInPhase) setActiveId(firstInPhase.id)
  }

  return (
    <main className="content-workspace" aria-label="Topic learning view">
      {phases.length > 0 && (
        <div className="phase-switcher" role="tablist" aria-label="Course phases">
          {phases.map((phase) => {
            const isActivePhase = phase.id === activePhaseId
            return (
              <button
                key={phase.id}
                type="button"
                role="tab"
                aria-selected={isActivePhase}
                className={`feedback-pill ${isActivePhase ? 'selected' : ''}`}
                onClick={() => handleSelectPhase(phase.id)}
              >
                P{phase.number}: {phase.title.split(':')[0]}
              </button>
            )
          })}
        </div>
      )}

      <nav className="topic-rail" aria-label="Learning topics">
        {phaseTopics.map((topic) => {
          const active = topic.id === baseActiveTopic.id
          const done = completedIds.includes(topic.id)
          const adapted = (topic.version ?? 1) > 1
          return (
            <button
              key={topic.id}
              type="button"
              className={`topic-tab ${active ? 'active' : ''}`}
              onClick={() => handleSelectTopic(topic.id)}
              aria-current={active ? 'page' : undefined}
            >
              <span className="topic-tab-left">
                <span className="topic-index">{topic.code}</span>
                <span className="topic-tab-title">{topic.shortTitle}</span>
              </span>
              <span className="topic-tab-right">
                {adapted && <span className="adapted-dot" title={`Adapted v${topic.version}`} />}
                {done && <span className="done-dot" title="Completed" />}
                <span className={`layer-chip layer-${topic.layer}`}>{topic.layer}</span>
              </span>
            </button>
          )
        })}
      </nav>

      <div className="split-grid">
        {/* Left column: Structured topic learning content */}
        <section className="panel info-panel" aria-label="Topic content details">
          <header className="info-header">
            <div className="info-eyebrow">
              {onBackToRoadmap && (
                <button type="button" className="feedback-pill" onClick={onBackToRoadmap}>
                  ← Roadmap
                </button>
              )}
              <span className={`layer-badge layer-${activeTopic.layer}`}>
                {activeTopic.layerLabel}
              </span>
              <span className="duration-label">{activeTopic.duration}</span>
              {isAdapted && (
                <span className="adapted-pill">
                  {showingOriginal ? 'Original v1' : `Adapted v${baseActiveTopic.version}`}
                </span>
              )}
            </div>
            <h1 className="topic-heading">{activeTopic.title}</h1>
            <p className="topic-summary">{activeTopic.summary}</p>
            {isAdapted && !showingOriginal && baseActiveTopic.adaptationNote && (
              <div className="adapted-note-box">
                <div className="adapted-note-head">
                  <strong>NexeraAI Adaptation:</strong>
                  <div className="adapted-note-actions">
                    {baseActiveTopic.original && (
                      <button
                        type="button"
                        className="feedback-pill"
                        onClick={() =>
                          setShowOriginalByTopic((prev) => ({
                            ...prev,
                            [baseActiveTopic.id]: true,
                          }))
                        }
                      >
                        Compare v1
                      </button>
                    )}
                    <button
                      type="button"
                      className="feedback-pill"
                      disabled={adapting}
                      onClick={handleResetAdapted}
                    >
                      Reset v1
                    </button>
                  </div>
                </div>
                <p>{baseActiveTopic.adaptationNote}</p>
              </div>
            )}
            {showingOriginal && (
              <div className="adapted-note-box">
                <div className="adapted-note-head">
                  <strong>Viewing Original v1 Baseline</strong>
                  <button
                    type="button"
                    className="feedback-pill"
                    onClick={() =>
                      setShowOriginalByTopic((prev) => ({
                        ...prev,
                        [baseActiveTopic.id]: false,
                      }))
                    }
                  >
                    Show Adapted v{baseActiveTopic.version}
                  </button>
                </div>
              </div>
            )}
            {adaptStatus && <p className="duration-label">{adaptStatus}</p>}
          </header>

          <div className="section-block">
            <span className="section-kicker">Core Concepts</span>
            <ul className="concept-list">
              {activeTopic.concepts.map((concept) => (
                <li key={concept.lead} className="concept-item">
                  <span className="concept-bullet" aria-hidden="true">
                    →
                  </span>
                  <span>
                    <strong>{concept.lead}:</strong> {concept.detail}
                  </span>
                </li>
              ))}
            </ul>
          </div>

          {Array.isArray(activeTopic.sections) && activeTopic.sections.length > 0 && (
            <div className="section-block">
              <span className="section-kicker">
                Deep Lesson Breakdown {activeTopic.contentSource === 'nvidia_transcript' ? '· Grounded in Video Transcript' : ''}
              </span>
              <div className="deep-sections-list">
                {activeTopic.sections.map((section) => (
                  <article key={`${section.heading}-${section.seconds}`} className="deep-section-card">
                    <div className="deep-section-head">
                      <strong>{section.heading}</strong>
                      <button
                        type="button"
                        className="chapter-time-btn"
                        onClick={() => setStartSeconds(section.seconds)}
                        title="Jump video to this section"
                      >
                        ▶ {section.time}
                      </button>
                    </div>
                    <p className="deep-section-body">{section.explanation}</p>
                    {section.keyTakeaway && (
                      <p className="deep-section-takeaway">
                        <strong>Key takeaway:</strong> {section.keyTakeaway}
                      </p>
                    )}
                  </article>
                ))}
              </div>
            </div>
          )}

          <div className="section-block">
            <span className="section-kicker">Applied Reference</span>
            <div className="code-card">
              <div className="code-card-head">
                <span>{activeTopic.exampleLabel}</span>
                <span>{activeTopic.shortTitle}</span>
              </div>
              <pre className="code-pre">
                <code>{activeTopic.exampleCode}</code>
              </pre>
            </div>
          </div>

          {activeTopic.transcriptRaw && (
            <details className="a2a-trace-details">
              <summary>View Full Raw Video Transcript</summary>
              <p className="transcript-raw-box">{activeTopic.transcriptRaw}</p>
            </details>
          )}

          <footer className="info-footer">
            <button
              type="button"
              className={`complete-btn ${isCompleted ? 'is-done' : ''}`}
              onClick={() => onToggleComplete?.(activeTopic.id)}
            >
              {isCompleted ? 'Completed ✓' : 'Mark Topic Complete'}
            </button>

            {onStartTopicQuiz && (
              <button
                type="button"
                className="start-test-btn"
                onClick={() => onStartTopicQuiz(baseActiveTopic.id)}
              >
                Take Topic Quiz →
              </button>
            )}

            <div className="feedback-group">
              <span className="feedback-label">Pace:</span>
              <div className="feedback-pills" role="group" aria-label="Topic difficulty feedback">
                {FEEDBACK_OPTIONS.map((option) => (
                  <button
                    key={option}
                    type="button"
                    className={`feedback-pill ${selectedFeedback === option ? 'selected' : ''}`}
                    onClick={() => handleFeedback(option)}
                  >
                    {option}
                  </button>
                ))}
              </div>
            </div>
          </footer>

          <div className="feedback-group" style={{ marginTop: '0.75rem', width: '100%' }}>
            <input
              type="text"
              value={currentNote}
              placeholder="What felt confusing? (optional 1-line note)"
              aria-label="Topic confusion note"
              style={{ flex: 1, padding: '0.45rem 0.7rem', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.14)', background: 'transparent', color: 'inherit' }}
              onChange={(e) => {
                setNoteSaved('')
                setNoteByTopic((prev) => ({ ...prev, [baseActiveTopic.id]: e.target.value }))
              }}
            />
            <button type="button" className="feedback-pill" onClick={handleSaveNote}>
              Save Note
            </button>
            {noteSaved && <span className="duration-label">{noteSaved}</span>}
          </div>
        </section>

        {/* Right column: Related topic video & key chapters */}
        <aside className="panel video-panel" aria-label="Topic video lesson">
          <div className="video-frame-wrap">
            <iframe
              key={`${activeVideo.id}-${startSeconds}`}
              className="video-iframe"
              src={embedSrc}
              title={activeVideo.title}
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            />
          </div>

          <div className="video-meta">
            <div>
              <h2 className="video-title">{activeVideo.title}</h2>
              <p className="video-source">
                Source: {activeVideo.channel}
                {aiVideo?.durationText ? ` · ${aiVideo.durationText}` : ''}
              </p>
            </div>
            <a
              className="video-ext-link"
              href={watchUrl}
              target="_blank"
              rel="noreferrer"
            >
              YouTube ↗
            </a>
          </div>

          {aiVideo && (
            <div className="adapted-note-box" style={{ marginBottom: '0.75rem' }}>
              <div className="adapted-note-head">
                <strong>AI Video Pick ({aiVideo.timeBoundMinutes || 'Time-bounded'})</strong>
                <div className="adapted-note-actions">
                  <button type="button" className="feedback-pill" onClick={() => handleVideoFeedback(true)}>
                    Helpful 👍
                  </button>
                  <button type="button" className="feedback-pill" onClick={() => handleVideoFeedback(false)}>
                    Try another 👎
                  </button>
                </div>
              </div>
              {aiVideo.reason && <p>{aiVideo.reason}</p>}
              {aiVideo.suggestedFocusTip && <p className="duration-label">Tip: {aiVideo.suggestedFocusTip}</p>}
              {videoMsg && <p className="duration-label">{videoMsg}</p>}
            </div>
          )}

          <div className="chapters-block">
            <span className="section-kicker">Key Moments</span>
            {smartVideoSeconds !== null && baseActiveTopic.recommendedVideoLabel && (
              <p className="duration-label">
                Smart Jump: {baseActiveTopic.recommendedVideoLabel}
              </p>
            )}
            <div className="chapter-list">
              {activeTopic.video.chapters.map((chapter) => {
                const isActive = startSeconds === chapter.seconds
                return (
                  <button
                    key={chapter.time}
                    type="button"
                    className={`chapter-btn ${isActive ? 'active' : ''}`}
                    onClick={() => setStartSeconds(chapter.seconds)}
                  >
                    <span>{chapter.label}</span>
                    <span className="chapter-time">{chapter.time}</span>
                  </button>
                )
              })}
            </div>
          </div>
        </aside>
      </div>
    </main>
  )
}

export default Content
