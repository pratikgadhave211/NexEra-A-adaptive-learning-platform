import { useEffect, useState } from 'react'
import { TOPICS as FALLBACK_TOPICS } from './topics.js'

const COURSE_ID = 'agentic-ai-foundations'
const FEEDBACK_OPTIONS = ['Too easy', 'Right', 'Too hard']

export function Content({ completedIds = [], onToggleComplete, refreshKey = 0 }) {
  const [topics, setTopics] = useState(FALLBACK_TOPICS)
  const [activeId, setActiveId] = useState(FALLBACK_TOPICS[0].id)
  const [startSeconds, setStartSeconds] = useState(0)
  const [feedbackByTopic, setFeedbackByTopic] = useState({})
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
      if (data.feedbackByTopic && typeof data.feedbackByTopic === 'object') {
        setFeedbackByTopic(data.feedbackByTopic)
      }
    } catch {
      // Keep fallback topics if NexeraAI API is offline
    }
  }

  useEffect(() => {
    loadTopicsFromApi()
  }, [refreshKey])

  const baseActiveTopic = topics.find((topic) => topic.id === activeId) ?? topics[0]
  const isAdapted = (baseActiveTopic.version ?? 1) > 1
  const showingOriginal = Boolean(showOriginalByTopic[baseActiveTopic.id]) && Boolean(baseActiveTopic.original)
  const activeTopic = showingOriginal ? baseActiveTopic.original : baseActiveTopic
  const isCompleted = completedIds.includes(baseActiveTopic.id)
  const selectedFeedback = feedbackByTopic[baseActiveTopic.id] ?? null

  const handleSelectTopic = (topicId) => {
    setActiveId(topicId)
    setStartSeconds(0)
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
        }),
      })
    } catch {
      // Non-blocking feedback save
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

  const embedSrc = `https://www.youtube.com/embed/${activeTopic.video.id}?rel=0&start=${startSeconds}`
  const watchUrl = `https://www.youtube.com/watch?v=${activeTopic.video.id}&t=${startSeconds}s`

  return (
    <main className="content-workspace" aria-label="Topic learning view">
      <nav className="topic-rail" aria-label="Learning topics">
        {topics.map((topic) => {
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

          <footer className="info-footer">
            <button
              type="button"
              className={`complete-btn ${isCompleted ? 'is-done' : ''}`}
              onClick={() => onToggleComplete?.(activeTopic.id)}
            >
              {isCompleted ? 'Completed ✓' : 'Mark Topic Complete'}
            </button>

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
        </section>

        {/* Right column: Related topic video & key chapters */}
        <aside className="panel video-panel" aria-label="Topic video lesson">
          <div className="video-frame-wrap">
            <iframe
              key={`${activeTopic.id}-${startSeconds}`}
              className="video-iframe"
              src={embedSrc}
              title={activeTopic.video.title}
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            />
          </div>

          <div className="video-meta">
            <div>
              <h2 className="video-title">{activeTopic.video.title}</h2>
              <p className="video-source">Source: {activeTopic.video.channel}</p>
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

          <div className="chapters-block">
            <span className="section-kicker">Key Moments</span>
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
