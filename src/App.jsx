import { useState } from 'react'
import './App.css'
import Content from './content.jsx'
import TestView from './TestView.jsx'
import { TOPICS } from './topics.js'

function App() {
  const [completedIds, setCompletedIds] = useState([])
  const [mode, setMode] = useState('learn')
  const [contentRefreshKey, setContentRefreshKey] = useState(0)

  const totalTopics = TOPICS.length
  const allTopicsCompleted = completedIds.length === totalTopics

  const toggleComplete = (topicId) => {
    setCompletedIds((prev) =>
      prev.includes(topicId) ? prev.filter((id) => id !== topicId) : [...prev, topicId],
    )
  }

  const handleAdaptationDone = () => {
    setContentRefreshKey((k) => k + 1)
    setMode('learn')
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            <span className="brand-dot" />
          </div>
          <div className="brand-text">
            <span className="brand-name">LearnFlow</span>
            <span className="brand-sub">Adaptive Learning Companion</span>
          </div>
        </div>

        <div className="topbar-meta">
          <span className="track-pill">Agentic AI Foundations</span>
          <span className="progress-pill">
            {completedIds.length} / {totalTopics} Topics Complete
          </span>
          {allTopicsCompleted && mode === 'learn' && (
            <button
              type="button"
              className="start-test-btn"
              onClick={() => setMode('test')}
            >
              Start Test →
            </button>
          )}
        </div>
      </header>

      {mode === 'test' ? (
        <TestView
          onBackToTopics={() => setMode('learn')}
          onAdaptationDone={handleAdaptationDone}
        />
      ) : (
        <>
          {allTopicsCompleted && (
            <div className="completion-banner">
              <div>
                <strong>All {totalTopics} topics completed!</strong>
                <span>
                  You are ready for the timed Quiz &amp; Scenario Assessment.
                </span>
              </div>
              <button
                type="button"
                className="start-test-btn"
                onClick={() => setMode('test')}
              >
                Start Test →
              </button>
            </div>
          )}
          <Content
            completedIds={completedIds}
            onToggleComplete={toggleComplete}
            refreshKey={contentRefreshKey}
          />
        </>
      )}
    </div>
  )
}

export default App
