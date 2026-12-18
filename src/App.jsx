import { useState } from 'react'
import './App.css'
import Content from './content.jsx'

function App() {
  const [completedIds, setCompletedIds] = useState([])

  const toggleComplete = (topicId) => {
    setCompletedIds((prev) =>
      prev.includes(topicId) ? prev.filter((id) => id !== topicId) : [...prev, topicId],
    )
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
            {completedIds.length} {completedIds.length === 1 ? 'Topic' : 'Topics'} Complete
          </span>
        </div>
      </header>

      <Content completedIds={completedIds} onToggleComplete={toggleComplete} />
    </div>
  )
}

export default App
