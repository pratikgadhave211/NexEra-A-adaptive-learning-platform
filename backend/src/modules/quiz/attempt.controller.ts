import type { Request, Response } from "express";
import mongoose from "mongoose";
import { getRouteParam } from "../../utils/http.js";
import { Attempt } from "./attempt.model.js";
import { Quiz, type IMcqQuiz } from "./quiz.model.js";

function validateAnsweredForQuiz(
  quiz: { type: string; options?: string[] },
  answered: unknown,
): string | null {
  if (typeof answered !== "number" || !Number.isFinite(answered)) {
    return "answered must be a finite number";
  }

  if (quiz.type === "mcq") {
    const options = (quiz as Partial<IMcqQuiz>).options;
    if (!Number.isInteger(answered) || answered < 0 || !Array.isArray(options) || answered >= options.length) {
      return "answered must be a valid integer option index";
    }
  }

  return null;
}

export async function createAttempt(req: Request, res: Response): Promise<void> {
  const userId = req.userId;
  if (!userId) {
    res.status(401).json({ error: "Unauthorized" });
    return;
  }

  const { questionId, courseId, topicId, answered, time_taken, sureness, timestamp } =
    (req.body ?? {}) as Record<string, unknown>;

  if (sureness !== undefined && sureness !== "low" && sureness !== "medium" && sureness !== "high") {
    res.status(400).json({ error: "sureness must be 'low', 'medium', or 'high'" });
    return;
  }

  if (typeof questionId !== "string" || !mongoose.isValidObjectId(questionId)) {
    res.status(400).json({ error: "Invalid questionId" });
    return;
  }

  if (typeof time_taken !== "number" || !Number.isFinite(time_taken) || time_taken < 0) {
    res.status(400).json({ error: "time_taken must be a non-negative finite number" });
    return;
  }

  let parsedTimestamp: Date | undefined;
  if (timestamp !== undefined) {
    const candidate = new Date(timestamp as string | number | Date);
    if (Number.isNaN(candidate.getTime())) {
      res.status(400).json({ error: "Invalid timestamp" });
      return;
    }
    parsedTimestamp = candidate;
  }

  const quiz = await Quiz.findById(questionId).lean();
  if (!quiz) {
    res.status(404).json({ error: "Question not found" });
    return;
  }

  if (courseId !== undefined && courseId !== quiz.courseId) {
    res.status(400).json({ error: "courseId does not match the question" });
    return;
  }

  if (topicId !== undefined && topicId !== quiz.topicId) {
    res.status(400).json({ error: "topicId does not match the question" });
    return;
  }

  const answerError = validateAnsweredForQuiz(quiz, answered);
  if (answerError) {
    res.status(400).json({ error: answerError });
    return;
  }

  const attempt = await Attempt.create({
    userId,
    questionId: quiz._id,
    courseId: quiz.courseId,
    topicId: quiz.topicId,
    answered,
    time_taken,
    ...(sureness ? { sureness } : {}),
    ...(parsedTimestamp ? { timestamp: parsedTimestamp } : {}),
  });

  res.status(201).json(attempt);
}

export async function fetchAttemptById(req: Request, res: Response): Promise<void> {
  const userId = req.userId;
  if (!userId) {
    res.status(401).json({ error: "Unauthorized" });
    return;
  }

  const id = getRouteParam(req.params.id);
  if (!mongoose.isValidObjectId(id)) {
    res.status(400).json({ error: "Invalid attempt id" });
    return;
  }

  const attempt = await Attempt.findOne({ _id: id, userId }).lean();
  if (!attempt) {
    res.status(404).json({ error: "Attempt not found" });
    return;
  }

  res.status(200).json(attempt);
}

export async function fetchAttemptsByQuestion(req: Request, res: Response): Promise<void> {
  const userId = req.userId;
  if (!userId) {
    res.status(401).json({ error: "Unauthorized" });
    return;
  }

  const questionId = getRouteParam(req.params.questionId);
  if (!mongoose.isValidObjectId(questionId)) {
    res.status(400).json({ error: "Invalid questionId" });
    return;
  }

  const attempts = await Attempt.find({ userId, questionId })
    .sort({ timestamp: -1 })
    .lean();
  res.status(200).json(attempts);
}

async function fetchAttemptsByField(
  req: Request,
  res: Response,
  field: "courseId" | "topicId",
): Promise<void> {
  const userId = req.userId;
  if (!userId) {
    res.status(401).json({ error: "Unauthorized" });
    return;
  }

  const value = getRouteParam(req.params[field]);
  if (!value) {
    res.status(400).json({ error: `${field} is required` });
    return;
  }

  const attempts = await Attempt.find({ userId, [field]: value })
    .sort({ timestamp: -1 })
    .lean();
  res.status(200).json(attempts);
}

export async function fetchAttemptsByCourse(req: Request, res: Response): Promise<void> {
  await fetchAttemptsByField(req, res, "courseId");
}

export async function fetchAttemptsByTopic(req: Request, res: Response): Promise<void> {
  await fetchAttemptsByField(req, res, "topicId");
}
