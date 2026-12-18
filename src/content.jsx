import { useState } from 'react'

const TOPICS = [
  {
    id: 'prompting',
    code: '01',
    shortTitle: 'Prompting',
    title: 'Prompt Engineering Foundations',
    layer: 'L3',
    layerLabel: 'L3 · Independent Application',
    duration: '12 min',
    summary:
      'Structure clear instructions, roles, and constraints so language models return reliable, repeatable outputs instead of vague guesses.',
    concepts: [
      {
        lead: 'Role & Context Framing',
        detail: 'Define who the model acts as and what boundaries apply before asking the question.',
      },
      {
        lead: 'Few-Shot Examples',
        detail: 'Provide 2–3 input/output pairs when formatting or tone consistency matters.',
      },
      {
        lead: 'Stepwise Reasoning',
        detail: 'Separate analysis from final output so complex tasks avoid premature errors.',
      },
    ],
    exampleLabel: 'Structured Prompt Pattern',
    exampleCode: `Role: Concise code reviewer
Task: Identify one logic bug in the snippet below.
Constraint: Respond with 1 cause + 1 fix in under 40 words.`,
    video: {
      id: '_ZvnD73m40o',
      title: 'Prompt Engineering Tutorial – Master ChatGPT and LLM Responses',
      channel: 'freeCodeCamp.org',
      chapters: [
        { label: 'Core prompting structure & clarity', time: '00:00', seconds: 0 },
        { label: 'Zero-shot vs. few-shot prompting', time: '08:45', seconds: 525 },
        { label: 'Controlling output format & constraints', time: '18:20', seconds: 1100 },
      ],
    },
  },
  {
    id: 'json',
    code: '02',
    shortTitle: 'JSON Schema',
    title: 'Structured Data with JSON',
    layer: 'L1',
    layerLabel: 'L1 · Foundation Learning',
    duration: '10 min',
    summary:
      'Represent nested objects, typed values, and arrays cleanly so AI responses can be parsed deterministically by application code.',
    concepts: [
      {
        lead: 'Key-Value Contracts',
        detail: 'Keys must use double quotes and map cleanly to expected string, number, boolean, or array types.',
      },
      {
        lead: 'Schema Validation',
        detail: 'Validate required fields before downstream logic consumes a model response.',
      },
      {
        lead: 'Composable Nesting',
        detail: 'Model entities like learner skill layers as predictable arrays of typed objects.',
      },
    ],
    exampleLabel: 'Learner Skill Snapshot (JSON)',
    exampleCode: `{
  "skill": "json-basics",
  "layer": "L1",
  "confidence": 0.72,
  "needsPractice": ["nested-arrays"]
}`,
    video: {
      id: 'iiADhChRriM',
      title: 'Learn JSON in 10 Minutes',
      channel: 'Web Dev Simplified',
      chapters: [
        { label: 'What JSON is and why APIs use it', time: '00:00', seconds: 0 },
        { label: 'Valid JSON syntax & data types', time: '02:15', seconds: 135 },
        { label: 'Nesting objects and parsing in code', time: '06:10', seconds: 370 },
      ],
    },
  },
  {
    id: 'api-basics',
    code: '03',
    shortTitle: 'API Basics',
    title: 'REST APIs & Request Lifecycle',
    layer: 'L2',
    layerLabel: 'L2 · Guided Practice',
    duration: '9 min',
    summary:
      'Connect frontend interfaces to backend models and data services using HTTP methods, headers, status codes, and JSON payloads.',
    concepts: [
      {
        lead: 'HTTP Verbs & Resources',
        detail: 'Use GET to read state, POST to submit evidence, and PATCH to update a learner roadmap.',
      },
      {
        lead: 'Headers & Auth',
        detail: 'Pass Content-Type and bearer credentials cleanly without leaking secrets in client code.',
      },
      {
        lead: 'Status Code Handling',
        detail: 'Distinguish 2xx success, 4xx client/validation issues, and 5xx transient server retries.',
      },
    ],
    exampleLabel: 'Submitting Evidence (Fetch)',
    exampleCode: `await fetch('/api/evidence', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ skillId: 'api-basics', correct: true })
});`,
    video: {
      id: '-mN3VyJuCjM',
      title: 'What Is REST API? Examples And How To Use It',
      channel: 'ByteByteGo',
      chapters: [
        { label: 'Client-server request & response flow', time: '00:00', seconds: 0 },
        { label: 'HTTP methods and endpoint design', time: '01:50', seconds: 110 },
        { label: 'Status codes & statelessness', time: '03:40', seconds: 220 },
      ],
    },
  },
  {
    id: 'tool-calling',
    code: '04',
    shortTitle: 'Tool Calling',
    title: 'AI Function & Tool Calling',
    layer: 'L0',
    layerLabel: 'L0 · Prerequisite Recovery',
    duration: '14 min',
    summary:
      'Enable an AI model to request deterministic external functions—checking schemas, running code, and looping results back safely.',
    concepts: [
      {
        lead: 'Tool Schema Declaration',
        detail: 'Describe each function name, purpose, and JSON parameter schema so the model knows when to call it.',
      },
      {
        lead: 'Execution Boundary',
        detail: 'The model proposes tool arguments; your application validates and executes the actual function.',
      },
      {
        lead: 'Tool Result Loop',
        detail: 'Return structured tool output back to the model so it grounds its final explanation in real data.',
      },
    ],
    exampleLabel: 'Tool Definition Contract',
    exampleCode: `{
  "name": "get_skill_layer",
  "description": "Fetch current L0-L4 layer for a skill",
  "input_schema": {
    "type": "object",
    "properties": { "skillId": { "type": "string" } },
    "required": ["skillId"]
  }
}`,
    video: {
      id: 'lyaoo1l_97E',
      title: 'Claude Tool Use in Python: Let AI Call Your Own Functions',
      channel: 'RashiCode',
      chapters: [
        { label: 'Why LLMs need deterministic tools', time: '00:00', seconds: 0 },
        { label: 'Defining input schemas & tool_use', time: '03:20', seconds: 200 },
        { label: 'Returning tool_result to complete the loop', time: '07:45', seconds: 465 },
      ],
    },
  },
]

const FEEDBACK_OPTIONS = ['Too easy', 'Right', 'Too hard']

export function Content({ completedIds = [], onToggleComplete }) {
  const [activeId, setActiveId] = useState(TOPICS[0].id)
  const [startSeconds, setStartSeconds] = useState(0)
  const [feedbackByTopic, setFeedbackByTopic] = useState({})

  const activeTopic = TOPICS.find((topic) => topic.id === activeId) ?? TOPICS[0]
  const isCompleted = completedIds.includes(activeTopic.id)
  const selectedFeedback = feedbackByTopic[activeTopic.id] ?? null

  const handleSelectTopic = (topicId) => {
    setActiveId(topicId)
    setStartSeconds(0)
  }

  const handleFeedback = (value) => {
    setFeedbackByTopic((prev) => ({
      ...prev,
      [activeTopic.id]: prev[activeTopic.id] === value ? null : value,
    }))
  }

  const embedSrc = `https://www.youtube.com/embed/${activeTopic.video.id}?rel=0&start=${startSeconds}`
  const watchUrl = `https://www.youtube.com/watch?v=${activeTopic.video.id}&t=${startSeconds}s`

  return (
    <main className="content-workspace" aria-label="Topic learning view">
      <nav className="topic-rail" aria-label="Learning topics">
        {TOPICS.map((topic) => {
          const active = topic.id === activeTopic.id
          const done = completedIds.includes(topic.id)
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
            </div>
            <h1 className="topic-heading">{activeTopic.title}</h1>
            <p className="topic-summary">{activeTopic.summary}</p>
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
