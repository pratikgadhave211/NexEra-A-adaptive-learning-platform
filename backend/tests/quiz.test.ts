import assert from "node:assert/strict";
import type { AddressInfo } from "node:net";
import { after, before, beforeEach, describe, it, mock } from "node:test";
import mongoose from "mongoose";
import { createApp } from "../src/app.js";
import { FAKE_USER_ID } from "../src/middleware/auth.js";
import { Attempt } from "../src/modules/quiz/attempt.model.js";
import { McqQuiz, NumericQuiz, Quiz } from "../src/modules/quiz/quiz.model.js";

function leanQuery<T>(result: T) {
  return {
    lean: async () => result,
    sort: () => ({
      lean: async () => result,
    }),
  };
}

describe("Quiz and Attempt schemas", () => {
  it("defines expected indexes on Quiz", () => {
    const indexes = Quiz.schema.indexes().map(([fields]) => fields);
    assert.deepEqual(indexes, [{ courseId: 1 }, { topicId: 1 }]);
  });

  it("defines expected indexes on Attempt", () => {
    const indexes = Attempt.schema.indexes().map(([fields]) => fields);
    assert.deepEqual(indexes, [
      { userId: 1 },
      { userId: 1, questionId: 1 },
      { userId: 1, courseId: 1 },
      { userId: 1, topicId: 1 },
    ]);
  });

  it("validates MCQ and Numeric quiz models", async () => {
    const validMcq = new McqQuiz({
      courseId: "course-1",
      topicId: "topic-1",
      question: "What is 2+2?",
      options: ["3", "4"],
      ans: 1,
    });
    await validMcq.validate();

    const invalidMcq = new McqQuiz({
      courseId: "course-1",
      topicId: "topic-1",
      question: "What is 2+2?",
      options: ["3", "4"],
      ans: 2,
    });
    await assert.rejects(() => invalidMcq.validate());

    const validNumeric = new NumericQuiz({
      courseId: "course-1",
      topicId: "topic-1",
      question: "What is 2+2?",
      answer: 4,
    });
    await validNumeric.validate();
  });

  it("validates Attempt model including zero answer and negative time_taken", async () => {
    const validAttempt = new Attempt({
      userId: FAKE_USER_ID,
      questionId: new mongoose.Types.ObjectId(),
      courseId: "course-1",
      topicId: "topic-1",
      answered: 0,
      time_taken: 10,
    });
    await validAttempt.validate();

    const invalidAttempt = new Attempt({
      userId: FAKE_USER_ID,
      questionId: new mongoose.Types.ObjectId(),
      courseId: "course-1",
      topicId: "topic-1",
      answered: 0,
      time_taken: -5,
    });
    await assert.rejects(() => invalidAttempt.validate());
  });
});

describe("Quiz and Attempt API routes", () => {
  let baseUrl = "";
  let closeServer: (() => Promise<void>) | undefined;

  before(async () => {
    const app = createApp();
    const server = await new Promise<ReturnType<typeof app.listen>>((resolve) => {
      const s = app.listen(0, "127.0.0.1", () => resolve(s));
    });
    const addr = server.address() as AddressInfo;
    baseUrl = `http://127.0.0.1:${addr.port}`;
    closeServer = () =>
      new Promise<void>((resolve, reject) => {
        server.close((err) => (err ? reject(err) : resolve()));
      });
  });

  after(async () => {
    if (closeServer) {
      await closeServer();
    }
  });

  beforeEach(() => {
    mock.restoreAll();
  });

  it("serves health check", async () => {
    const res = await fetch(`${baseUrl}/health`);
    assert.equal(res.status, 200);
    assert.deepEqual(await res.json(), { status: "ok" });
  });

  it("POST /api/add-quiz creates mcq and numeric quizzes and rejects invalid payloads", async () => {
    const mcqDoc = {
      _id: new mongoose.Types.ObjectId().toString(),
      courseId: "c1",
      topicId: "t1",
      type: "mcq",
      metadata: { difficulty: "easy" },
      question: "Pick B",
      options: ["A", "B"],
      ans: 1,
    };

    const createMcqMock = mock.method(McqQuiz, "create", async () => mcqDoc as never);
    const mcqRes = await fetch(`${baseUrl}/api/add-quiz`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        courseId: "c1",
        topicId: "t1",
        type: "mcq",
        metadata: { difficulty: "easy" },
        question: "Pick B",
        options: ["A", "B"],
        ans: 1,
      }),
    });
    assert.equal(mcqRes.status, 201);
    assert.deepEqual(await mcqRes.json(), mcqDoc);
    assert.equal(createMcqMock.mock.callCount(), 1);

    const numericDoc = {
      _id: new mongoose.Types.ObjectId().toString(),
      courseId: "c1",
      topicId: "t1",
      type: "numeric",
      metadata: {},
      question: "Value of pi rounded?",
      answer: 3.14,
    };
    const createNumericMock = mock.method(NumericQuiz, "create", async () => numericDoc as never);
    const numRes = await fetch(`${baseUrl}/api/add-quiz`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        courseId: "c1",
        topicId: "t1",
        type: "numeric",
        question: "Value of pi rounded?",
        answer: 3.14,
      }),
    });
    assert.equal(numRes.status, 201);
    assert.deepEqual(await numRes.json(), numericDoc);
    assert.equal(createNumericMock.mock.callCount(), 1);

    const badRes = await fetch(`${baseUrl}/api/add-quiz`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        courseId: "c1",
        topicId: "t1",
        type: "mcq",
        question: "Bad index",
        options: ["A", "B"],
        ans: 5,
      }),
    });
    assert.equal(badRes.status, 400);
  });

  it("GET /api/quiz/question/:id, /questions/course/:courseId, /questions/topic/:topicId", async () => {
    const qId = new mongoose.Types.ObjectId().toString();
    const qDoc = { _id: qId, courseId: "c1", topicId: "t1", type: "numeric", question: "1+1", answer: 2 };

    mock.method(Quiz, "findById", () => leanQuery(qDoc) as never);
    const byIdRes = await fetch(`${baseUrl}/api/quiz/question/${qId}`);
    assert.equal(byIdRes.status, 200);
    assert.deepEqual(await byIdRes.json(), qDoc);

    const badIdRes = await fetch(`${baseUrl}/api/quiz/question/not-an-objectid`);
    assert.equal(badIdRes.status, 400);

    mock.method(Quiz, "findById", () => leanQuery(null) as never);
    const missingRes = await fetch(`${baseUrl}/api/quiz/question/${qId}`);
    assert.equal(missingRes.status, 404);

    const findMock = mock.method(Quiz, "find", () => leanQuery([qDoc]) as never);
    const byCourseRes = await fetch(`${baseUrl}/api/quiz/questions/course/c1`);
    assert.equal(byCourseRes.status, 200);
    assert.deepEqual(await byCourseRes.json(), [qDoc]);
    assert.deepEqual(findMock.mock.calls[0]?.arguments[0], { courseId: "c1" });

    const byTopicRes = await fetch(`${baseUrl}/api/quiz/questions/topic/t1`);
    assert.equal(byTopicRes.status, 200);
    assert.deepEqual(await byTopicRes.json(), [qDoc]);
    assert.deepEqual(findMock.mock.calls[1]?.arguments[0], { topicId: "t1" });
  });

  it("POST /api/quiz/attempt and GET fetch-attempt(s) routes use fakeAuthMiddleware userId", async () => {
    const qId = new mongoose.Types.ObjectId().toString();
    const aId = new mongoose.Types.ObjectId().toString();
    const quizDoc = {
      _id: qId,
      courseId: "c1",
      topicId: "t1",
      type: "mcq",
      options: ["A", "B"],
      ans: 1,
    };
    const attemptDoc = {
      _id: aId,
      userId: FAKE_USER_ID,
      questionId: qId,
      courseId: "c1",
      topicId: "t1",
      answered: 1,
      time_taken: 15,
    };

    mock.method(Quiz, "findById", () => leanQuery(quizDoc) as never);
    const createAttemptMock = mock.method(Attempt, "create", async (payload: unknown) => {
      assert.equal((payload as { userId: string }).userId, FAKE_USER_ID);
      assert.equal((payload as { courseId: string }).courseId, "c1");
      assert.equal((payload as { topicId: string }).topicId, "t1");
      return attemptDoc as never;
    });

    const createRes = await fetch(`${baseUrl}/api/quiz/attempt`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        questionId: qId,
        answered: 1,
        time_taken: 15,
      }),
    });
    assert.equal(createRes.status, 201);
    assert.deepEqual(await createRes.json(), attemptDoc);
    assert.equal(createAttemptMock.mock.callCount(), 1);

    const outOfRangeRes = await fetch(`${baseUrl}/api/quiz/attempt`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        questionId: qId,
        answered: 2,
        time_taken: 15,
      }),
    });
    assert.equal(outOfRangeRes.status, 400);

    const findOneMock = mock.method(Attempt, "findOne", () => leanQuery(attemptDoc) as never);
    const fetchOneRes = await fetch(`${baseUrl}/api/quiz/fetch-attempt/${aId}`);
    assert.equal(fetchOneRes.status, 200);
    assert.deepEqual(await fetchOneRes.json(), attemptDoc);
    assert.deepEqual(findOneMock.mock.calls[0]?.arguments[0], {
      _id: aId,
      userId: FAKE_USER_ID,
    });

    const findAttemptsMock = mock.method(Attempt, "find", () => leanQuery([attemptDoc]) as never);
    const byQuestionRes = await fetch(`${baseUrl}/api/quiz/fetch-attempts/${qId}`);
    assert.equal(byQuestionRes.status, 200);
    assert.deepEqual(await byQuestionRes.json(), [attemptDoc]);
    assert.deepEqual(findAttemptsMock.mock.calls[0]?.arguments[0], {
      userId: FAKE_USER_ID,
      questionId: qId,
    });

    const byCourseRes = await fetch(`${baseUrl}/api/quiz/fetch-attempts/course/c1`);
    assert.equal(byCourseRes.status, 200);
    assert.deepEqual(await byCourseRes.json(), [attemptDoc]);
    assert.deepEqual(findAttemptsMock.mock.calls[1]?.arguments[0], {
      userId: FAKE_USER_ID,
      courseId: "c1",
    });

    const byTopicRes = await fetch(`${baseUrl}/api/quiz/fetch-attempts/topic/t1`);
    assert.equal(byTopicRes.status, 200);
    assert.deepEqual(await byTopicRes.json(), [attemptDoc]);
    assert.deepEqual(findAttemptsMock.mock.calls[2]?.arguments[0], {
      userId: FAKE_USER_ID,
      topicId: "t1",
    });
  });
});
