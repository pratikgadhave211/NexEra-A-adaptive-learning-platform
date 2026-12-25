import { useEffect, useState } from 'react'
import './App.css'
import CoursesView from './CoursesView.jsx'
import RoadmapView from './RoadmapView.jsx'
import Content from './content.jsx'
import TestView from './TestView.jsx'
import { TOPICS } from './topics.js'

function App() {
  const [completedIds, setCompletedIds] = useState([])
  const [totalTopics, setTotalTopics] = useState(TOPICS.length)
  const [mode, setMode] = useState('courses') // 'courses' | 'roadmap' | 'learn' | 'test'
  const [selectedCourseId, setSelectedCourseId] = useState('agentic-ai-foundations')
  const [selectedTopicId, setSelectedTopicId] = useState(TOPICS[0].id)
  const [testTopicId, setTestTopicId] = useState(null) // null = full course test
  const [contentRefreshKey, setContentRefreshKey] = useState(0)

  useEffect(() => {
    fetch(`/api/nexera/topics/${selectedCourseId}`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (Array.isArray(data?.topics) && data.topics.length > 0) {
          setTotalTopics(data.topics.length)
        }
        const savedDone = data?.userDna?.completedTopicIds
        if (Array.isArray(savedDone) && savedDone.length > 0) {
          setCompletedIds((prev) => Array.from(new Set([...prev, ...savedDone])))
        }
      })
      .catch(() => {})
  }, [selectedCourseId, contentRefreshKey])

  const toggleComplete = (topicId) => {
    setCompletedIds((prev) =>
      prev.includes(topicId) ? prev.filter((id) => id !== topicId) : [...prev, topicId],
    )
  }

  const handleAdaptationDone = () => {
    setContentRefreshKey((k) => k + 1)
    setMode('roadmap')
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <button
          type="button"
          className="brand"
          style={{ background: 'none', border: 0, padding: 0, cursor: 'pointer', textAlign: 'left' }}
          onClick={() => setMode('courses')}
        >
          <div className="brand-mark" aria-hidden="true">
            <span className="brand-dot" />
          </div>
          <div className="brand-text">
            <span className="brand-name">NexEra</span>
            <span className="brand-sub">Adaptive Learning Companion</span>
          </div>
        </button>

        <div className="topbar-meta">
          <button type="button" className="feedback-pill" onClick={() => setMode('courses')}>
            Courses
          </button>
          <button type="button" className="feedback-pill" onClick={() => setMode('roadmap')}>
            Roadmap
          </button>
          <span className="progress-pill">
            {completedIds.length} / {totalTopics} Complete
          </span>
        </div>
      </header>

      {mode === 'courses' && (
        <CoursesView
          completedIds={completedIds}
          onSelectCourse={(cid) => {
            setSelectedCourseId(cid)
            setMode('roadmap')
          }}
        />
      )}

      {mode === 'roadmap' && (
        <RoadmapView
          courseId={selectedCourseId}
          completedIds={completedIds}
          refreshKey={contentRefreshKey}
          onBackToCourses={() => setMode('courses')}
          onSelectTopic={(tid) => {
            setSelectedTopicId(tid)
            setMode('learn')
          }}
          onStartCourseTest={() => {
            setTestTopicId(null)
            setMode('test')
          }}
        />
      )}

      {mode === 'learn' && (
        <Content
          initialTopicId={selectedTopicId}
          completedIds={completedIds}
          onToggleComplete={toggleComplete}
          onBackToRoadmap={() => setMode('roadmap')}
          onStartTopicQuiz={(tid) => {
            setSelectedTopicId(tid)
            setTestTopicId(tid)
            setMode('test')
          }}
          refreshKey={contentRefreshKey}
        />
      )}

      {mode === 'test' && (
        <TestView
          topicId={testTopicId}
          onBackToTopics={() => setMode(testTopicId ? 'learn' : 'roadmap')}
          onBackToRoadmap={() => setMode('roadmap')}
          onAdaptationDone={handleAdaptationDone}
        />
      )}
    </div>
  )
}

export default App
