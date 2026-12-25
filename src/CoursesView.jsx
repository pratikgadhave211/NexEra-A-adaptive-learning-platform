import { useEffect, useState } from 'react'
import { TOPICS } from './topics.js'

const FALLBACK_COURSES = [
  {
    id: 'agentic-ai-foundations',
    title: 'Agentic AI Foundations',
    subtitle: 'Master prompting, structured JSON, REST APIs, and deterministic AI tool calling.',
    level: 'Beginner → Applied',
    estimatedTime: '~45 min',
    topicCount: TOPICS.length,
    tags: ['Prompting', 'JSON', 'APIs', 'Tool Calling'],
  },
]

export function CoursesView({ completedIds = [], onSelectCourse }) {
  const [courses, setCourses] = useState(FALLBACK_COURSES)

  useEffect(() => {
    fetch('/api/nexera/courses')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (Array.isArray(data?.courses) && data.courses.length > 0) {
          setCourses(data.courses)
        }
      })
      .catch(() => {})
  }, [])

  return (
    <main className="courses-page" aria-label="Available courses">
      <header className="courses-hero">
        <span className="section-kicker">Your Learning Tracks</span>
        <h1 className="topic-heading">Choose a Course to Start Your Living Roadmap</h1>
        <p className="topic-summary">
          Each course opens an interactive milestone path that adapts to your quiz performance and learning DNA.
        </p>
      </header>

      <div className="courses-grid">
        {courses.map((course) => {
          const pct = course.topicCount
            ? Math.round((completedIds.length / course.topicCount) * 100)
            : 0
          return (
            <article key={course.id} className="panel course-card">
              <div className="info-eyebrow">
                <span className="track-pill">{course.level}</span>
                <span className="duration-label">{course.estimatedTime}</span>
                <span className="duration-label">{course.topicCount} Levels</span>
              </div>

              <h2 className="course-card-title">{course.title}</h2>
              <p className="topic-summary">{course.subtitle}</p>

              <div className="course-tags">
                {(course.tags || []).map((tag) => (
                  <span key={tag} className="feedback-pill">
                    {tag}
                  </span>
                ))}
              </div>

              <div className="course-progress-wrap">
                <div className="course-progress-bar">
                  <div className="course-progress-fill" style={{ width: `${pct}%` }} />
                </div>
                <span className="duration-label">
                  {completedIds.length} / {course.topicCount} completed ({pct}%)
                </span>
              </div>

              <button
                type="button"
                className="start-test-btn course-open-btn"
                onClick={() => onSelectCourse(course.id)}
              >
                Open Roadmap →
              </button>
            </article>
          )
        })}
      </div>
    </main>
  )
}

export default CoursesView
