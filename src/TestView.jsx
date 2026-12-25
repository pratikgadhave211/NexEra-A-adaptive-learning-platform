import { useEffect, useState } from 'react'

const COURSE_ID = 'agentic-ai-foundations'
const SURENESS_OPTIONS = [
  { value: 'low', label: 'Low' },
  { value: 'medium', label: 'Medium' },
  { value: 'high', label: 'High' },
]

function formatSeconds(sec) {
  const safe = Math.max(0, Math.floor(sec))
  const mins = Math.floor(safe / 60)
  const rem = safe % 60
  return `${mins}:${String(rem).padStart(2, '0')}`
}

function TestView({ topicId = null, onBackToTopics, onBackToRoadmap, onAdaptationDone }) {
  const [questions, setQuestions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [currentIndex, setCurrentIndex] = useState(0)
  const [selectedOption, setSelectedOption] = useState(null)
  const [sureness, setSureness] = useState('medium')
  const [secondsLeft, setSecondsLeft] = useState(0)
  const [submitting, setSubmitting] = useState(false)
  const [feedback, setFeedback] = useState(null)
  const [results, setResults] = useState([])
  const [finished, setFinished] = useState(false)
  const [adapting, setAdapting] = useState(false)
  const [adaptResult, setAdaptResult] = useState(null)
  const [adaptError, setAdaptError] = useState(null)

  const loadQuestions = async () => {
    setLoading(true)
    setError(null)
    setCurrentIndex(0)
    setSelectedOption(null)
    setSureness('medium')
    setFeedback(null)
    setResults([])
    setFinished(false)
    setAdaptResult(null)
    setAdaptError(null)

    try {
      const endpoint = topicId
        ? `/api/quiz/questions/topic/${topicId}`
        : `/api/quiz/questions/course/${COURSE_ID}`
      const res = await fetch(endpoint)
      if (!res.ok) {
        throw new Error(`Failed to load questions (${res.status})`)
      }
      const data = await res.json()
      if (!Array.isArray(data) || data.length === 0) {
        throw new Error('No questions found in MongoDB for this topic/course.')
      }
      setQuestions(data)
      setSecondsLeft(data[0].timeRequiredSeconds ?? 60)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load test questions')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadQuestions()
  }, [topicId])

  const currentQuestion = questions[currentIndex]

  useEffect(() => {
    if (loading || finished || !currentQuestion || feedback) {
      return undefined
    }

    const timer = setInterval(() => {
      setSecondsLeft((prev) => (prev > 0 ? prev - 1 : 0))
    }, 1000)

    return () => clearInterval(timer)
  }, [loading, finished, currentQuestion, feedback])

  const submitAnswer = async () => {
    if (!currentQuestion || selectedOption === null || submitting || feedback) {
      return
    }

    setSubmitting(true)
    setError(null)

    const limit = currentQuestion.timeRequiredSeconds ?? 60
    const timeTaken = Math.max(1, limit - secondsLeft)
    const isCorrect = selectedOption === currentQuestion.ans

    try {
      const res = await fetch('/api/quiz/attempt', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          questionId: currentQuestion._id,
          courseId: currentQuestion.courseId,
          topicId: currentQuestion.topicId,
          answered: selectedOption,
          time_taken: timeTaken,
          sureness,
        }),
      })

      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.error || `Failed to save attempt (${res.status})`)
      }

      const attempt = await res.json()
      const entry = {
        questionId: currentQuestion._id,
        kind: currentQuestion.metadata?.kind === 'scenario' ? 'scenario' : 'quiz',
        topicTitle: currentQuestion.metadata?.topicTitle || currentQuestion.topicId,
        question: currentQuestion.question,
        selectedOption,
        correctOption: currentQuestion.ans,
        options: currentQuestion.options,
        isCorrect,
        timeTaken,
        timeLimit: limit,
        attemptId: attempt._id,
      }

      setResults((prev) => [...prev, entry])
      setFeedback({
        isCorrect,
        correctAnswerText: currentQuestion.options[currentQuestion.ans],
        explanation: currentQuestion.metadata?.explanation || '',
        timeTaken,
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to submit answer')
    } finally {
      setSubmitting(false)
    }
  }

  const handleNext = () => {
    if (currentIndex + 1 >= questions.length) {
      setFinished(true)
      return
    }
    const nextIdx = currentIndex + 1
    setCurrentIndex(nextIdx)
    setSelectedOption(null)
    setSureness('medium')
    setFeedback(null)
    setSecondsLeft(questions[nextIdx].timeRequiredSeconds ?? 60)
  }

  if (loading) {
    return (
      <main className="panel test-panel">
        <p className="test-status">Loading quiz and scenario questions from MongoDB…</p>
      </main>
    )
  }

  if (error && questions.length === 0) {
    return (
      <main className="panel test-panel">
        <p className="test-error">{error}</p>
        <div className="test-actions">
          <button type="button" className="complete-btn" onClick={loadQuestions}>
            Retry
          </button>
          <button type="button" className="feedback-pill" onClick={onBackToTopics}>
            Back to Topics
          </button>
        </div>
      </main>
    )
  }

  const runAdaptation = async () => {
    setAdapting(true)
    setAdaptError(null)
    try {
      const res = await fetch('/api/nexera/analyze-and-adapt', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ courseId: COURSE_ID }),
      })
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.detail || body.error || `Adaptation failed (${res.status})`)
      }
      const data = await res.json()
      setAdaptResult(data)
    } catch (err) {
      setAdaptError(err instanceof Error ? err.message : 'Unable to run NexeraAI adaptation')
    } finally {
      setAdapting(false)
    }
  }

  if (finished) {
    const correctCount = results.filter((r) => r.isCorrect).length
    const quizResults = results.filter((r) => r.kind === 'quiz')
    const scenarioResults = results.filter((r) => r.kind === 'scenario')
    const totalTime = results.reduce((sum, r) => sum + r.timeTaken, 0)

    return (
      <main className="panel test-panel">
        <header className="test-header">
          <div>
            <span className="section-kicker">Assessment Complete</span>
            <h1 className="topic-heading">
              Score: {correctCount} / {results.length}
            </h1>
          </div>
          <div className="test-summary-pills">
            <span className="track-pill">
              Quiz: {quizResults.filter((r) => r.isCorrect).length}/{quizResults.length}
            </span>
            <span className="track-pill">
              Scenario: {scenarioResults.filter((r) => r.isCorrect).length}/{scenarioResults.length}
            </span>
            <span className="progress-pill">Time: {formatSeconds(totalTime)}</span>
          </div>
        </header>

        <div className="test-review-list">
          {results.map((item, idx) => (
            <div
              key={item.questionId}
              className={`test-review-item ${item.isCorrect ? 'is-correct' : 'is-wrong'}`}
            >
              <div className="test-review-head">
                <span className="test-kind-badge">
                  Q{idx + 1} · {item.kind === 'scenario' ? 'Scenario' : 'Quiz'} · {item.topicTitle}
                </span>
                <span className="duration-label">
                  {item.isCorrect ? 'Correct' : 'Incorrect'} · {item.timeTaken}s / {item.timeLimit}s
                </span>
              </div>
              <p className="test-review-question">{item.question}</p>
              <p className="test-review-answer">
                Your answer: <strong>{item.options[item.selectedOption]}</strong>
                {!item.isCorrect && (
                  <>
                    {' · '}Correct: <strong>{item.options[item.correctOption]}</strong>
                  </>
                )}
              </p>
            </div>
          ))}
        </div>

        {adaptError && <p className="test-error">{adaptError}</p>}

        {adaptResult?.analysis && (
          <section className="adaptation-verdict-box">
            <div className="adaptation-verdict-head">
              <span className="section-kicker">
                NexeraAI Verdict ({adaptResult.llmMode === 'nvidia' ? adaptResult.llmModel : 'Fallback Rules'})
              </span>
              <span className="track-pill">
                Path: {adaptResult.analysis.suggestedPath} · Adapted {adaptResult.adaptedCount} topic(s)
              </span>
            </div>
            <p className="adaptation-verdict-summary">{adaptResult.analysis.patternSummary}</p>
            {adaptResult.analysis.overallJudgment && (
              <div className="judgment-strip">
                <span className="track-pill">
                  Mental: {adaptResult.analysis.overallJudgment.mentalPreparedness}
                </span>
                <span className="track-pill">
                  Logic: {adaptResult.analysis.overallJudgment.logicalHandling}
                </span>
                <span className="track-pill">
                  Balance: {adaptResult.analysis.overallJudgment.conceptVsApplication}
                </span>
                <span className="track-pill">
                  Next: {adaptResult.analysis.overallJudgment.readinessForNext}
                </span>
              </div>
            )}
            {adaptResult.userDna && (
              <p className="duration-label" style={{ marginBottom: '0.65rem' }}>
                User DNA · Style: <strong>{adaptResult.userDna.learningStyle?.bestFormat}</strong> ·
                Pace: <strong>{adaptResult.userDna.mentalAbility?.paceHabit}</strong> ·
                Sureness: <strong>{adaptResult.userDna.mentalAbility?.surenessProfile}</strong>
              </p>
            )}
            <div className="adaptation-verdict-grid">
              {adaptResult.analysis.topics?.map((t) => (
                <div key={t.topicId} className="adaptation-verdict-chip">
                  <strong>{t.topicId}</strong>
                  <span>
                    {t.recommendedLayer} · gap: {t.gapType} · pace: {t.learnerPace} · {t.contentVerdict}
                  </span>
                </div>
              ))}
            </div>

            {adaptResult.validationVerdict && (
              <div className="validator-summary-box">
                <div className="adapted-note-head">
                  <strong>
                    Reflective Validator ({adaptResult.validationVerdict.aligned ? 'Aligned ✓' : 'Finalized'})
                    {' · '}Round {adaptResult.validationVerdict.roundNumber ?? 0}
                  </strong>
                  <div className="course-tags">
                    {(adaptResult.validationVerdict.checks || []).map((c) => (
                      <span
                        key={c.agent}
                        className={`validator-pill ${c.status === 'passed' ? 'is-pass' : 'is-retry'}`}
                      >
                        {c.agent}: {c.status}
                      </span>
                    ))}
                  </div>
                </div>
                <p className="duration-label" style={{ margin: '4px 0 0' }}>
                  {adaptResult.validationVerdict.summary}
                </p>
                {Array.isArray(adaptResult.a2aTrace) && adaptResult.a2aTrace.length > 0 && (
                  <details className="a2a-trace-details">
                    <summary>View A2A Collaboration Trace ({adaptResult.a2aTrace.length} messages)</summary>
                    <ul className="a2a-trace-list">
                      {adaptResult.a2aTrace.map((msg, i) => (
                        <li key={i}>
                          <code>[{msg.sender} → {msg.recipient}] ({msg.intent})</code> {msg.summary}
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
              </div>
            )}
          </section>
        )}

        <div className="test-actions">
          {!adaptResult ? (
            <button
              type="button"
              className="start-test-btn"
              disabled={adapting}
              onClick={runAdaptation}
            >
              {adapting ? 'Analyzing & Rewriting Content…' : 'Analyze & Adapt Content (NexeraAI) →'}
            </button>
          ) : (
            <button
              type="button"
              className="start-test-btn"
              onClick={() => (onAdaptationDone ? onAdaptationDone() : onBackToTopics())}
            >
              View Adapted Content →
            </button>
          )}
          <button type="button" className="complete-btn" onClick={loadQuestions}>
            Retake Test
          </button>
          {onBackToRoadmap && (
            <button type="button" className="feedback-pill" onClick={onBackToRoadmap}>
              Back to Roadmap
            </button>
          )}
          <button type="button" className="feedback-pill" onClick={onBackToTopics}>
            Back to Topic
          </button>
        </div>
      </main>
    )
  }

  const isScenario = currentQuestion.metadata?.kind === 'scenario'
  const scenarioContext = currentQuestion.metadata?.scenarioContext
  const topicTitle = currentQuestion.metadata?.topicTitle || currentQuestion.topicId
  const layer = currentQuestion.metadata?.layer || 'L1'
  const timeLimit = currentQuestion.timeRequiredSeconds ?? 60

  return (
    <main className="panel test-panel" aria-label="Course Quiz and Scenario Test">
      <header className="test-header">
        <div className="test-meta-row">
          <span className={`test-kind-badge ${isScenario ? 'is-scenario' : 'is-quiz'}`}>
            {isScenario ? 'Scenario Question' : 'Quiz Question'}
          </span>
          <span className={`layer-badge layer-${layer}`}>{topicTitle}</span>
          <span className="duration-label">
            Question {currentIndex + 1} of {questions.length}
          </span>
        </div>

        <div className="test-timer-wrap">
          <span className={`test-timer ${secondsLeft <= 10 ? 'is-low' : ''}`}>
            Time Left: {formatSeconds(secondsLeft)} / {formatSeconds(timeLimit)}
          </span>
          <button type="button" className="feedback-pill" onClick={onBackToTopics}>
            Exit Test
          </button>
        </div>
      </header>

      {scenarioContext && (
        <div className="scenario-box">
          <span className="section-kicker">Scenario</span>
          <p className="scenario-text">{scenarioContext}</p>
        </div>
      )}

      <h1 className="topic-heading test-question-title">{currentQuestion.question}</h1>

      <div className="test-options" role="radiogroup" aria-label="Answer options">
        {currentQuestion.options.map((option, idx) => {
          const isSelected = selectedOption === idx
          const isCorrectOption = feedback && idx === currentQuestion.ans
          const isWrongSelected = feedback && isSelected && !feedback.isCorrect

          return (
            <button
              key={option}
              type="button"
              disabled={Boolean(feedback)}
              className={[
                'test-option-btn',
                isSelected ? 'is-selected' : '',
                isCorrectOption ? 'is-correct' : '',
                isWrongSelected ? 'is-wrong' : '',
              ]
                .filter(Boolean)
                .join(' ')}
              onClick={() => setSelectedOption(idx)}
            >
              <span className="test-option-index">{String.fromCharCode(65 + idx)}</span>
              <span>{option}</span>
            </button>
          )
        })}
      </div>

      {error && <p className="test-error">{error}</p>}

      {feedback && (
        <div className={`test-feedback ${feedback.isCorrect ? 'is-correct' : 'is-wrong'}`}>
          <strong>
            {feedback.isCorrect
              ? `Correct! Recorded in ${feedback.timeTaken}s.`
              : `Incorrect. Correct answer: ${feedback.correctAnswerText}`}
          </strong>
          {feedback.explanation && <p>{feedback.explanation}</p>}
        </div>
      )}

      {!feedback && (
        <div className="feedback-group" style={{ marginTop: '0.75rem' }}>
          <span className="feedback-label">How sure are you?</span>
          <div className="feedback-pills" role="group" aria-label="Answer sureness">
            {SURENESS_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                className={`feedback-pill ${sureness === opt.value ? 'selected' : ''}`}
                onClick={() => setSureness(opt.value)}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>
      )}

      <footer className="test-actions">
        {!feedback ? (
          <button
            type="button"
            className="complete-btn"
            disabled={selectedOption === null || submitting}
            onClick={submitAnswer}
          >
            {submitting ? 'Saving Attempt…' : 'Submit Answer'}
          </button>
        ) : (
          <button type="button" className="complete-btn" onClick={handleNext}>
            {currentIndex + 1 >= questions.length ? 'View Results' : 'Next Question →'}
          </button>
        )}
      </footer>
    </main>
  )
}

export default TestView
