import type { Request, Response } from "express";
import mongoose from "mongoose";
import { getRouteParam } from "../../utils/http.js";
import { McqQuiz, NumericQuiz, Quiz, QUIZ_TYPES } from "./quiz.model.js";

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export async function addQuiz(req: Request, res: Response): Promise<void> {
  const { courseId, topicId, type, metadata, question, options, ans, answer, timeRequiredSeconds } =
    (req.body ?? {}) as Record<string, unknown>;

  if (typeof courseId !== "string" || !courseId.trim()) {
    res.status(400).json({ error: "courseId is required" });
    return;
  }

  if (typeof topicId !== "string" || !topicId.trim()) {
    res.status(400).json({ error: "topicId is required" });
    return;
  }

  if (typeof question !== "string" || !question.trim()) {
    res.status(400).json({ error: "question is required" });
    return;
  }

  if (typeof type !== "string" || !QUIZ_TYPES.includes(type as (typeof QUIZ_TYPES)[number])) {
    res.status(400).json({ error: "type must be either 'mcq' or 'numeric'" });
    return;
  }

  if (metadata !== undefined && !isPlainObject(metadata)) {
    res.status(400).json({ error: "metadata must be a JSON object" });
    return;
  }

  if (
    timeRequiredSeconds !== undefined &&
    (typeof timeRequiredSeconds !== "number" ||
      !Number.isFinite(timeRequiredSeconds) ||
      timeRequiredSeconds < 1)
  ) {
    res.status(400).json({ error: "timeRequiredSeconds must be a finite number >= 1" });
    return;
  }

  const basePayload = {
    courseId: courseId.trim(),
    topicId: topicId.trim(),
    metadata: metadata ?? {},
    question: question.trim(),
    ...(timeRequiredSeconds !== undefined ? { timeRequiredSeconds } : {}),
  };

  if (type === "mcq") {
    if (
      !Array.isArray(options) ||
      options.length === 0 ||
      !options.every((opt) => typeof opt === "string")
    ) {
      res.status(400).json({ error: "options must be a non-empty array of strings" });
      return;
    }

    if (typeof ans !== "number" || !Number.isInteger(ans) || ans < 0 || ans >= options.length) {
      res.status(400).json({ error: "ans must be a valid integer index in options" });
      return;
    }

    const created = await McqQuiz.create({
      ...basePayload,
      options,
      ans,
    });
    res.status(201).json(created);
    return;
  }

  if (typeof answer !== "number" || !Number.isFinite(answer)) {
    res.status(400).json({ error: "answer must be a finite number" });
    return;
  }

  const created = await NumericQuiz.create({
    ...basePayload,
    answer,
  });
  res.status(201).json(created);
}

export async function getQuestionById(req: Request, res: Response): Promise<void> {
  const id = getRouteParam(req.params.id);
  if (!mongoose.isValidObjectId(id)) {
    res.status(400).json({ error: "Invalid question id" });
    return;
  }

  const question = await Quiz.findById(id).lean();
  if (!question) {
    res.status(404).json({ error: "Question not found" });
    return;
  }

  res.status(200).json(question);
}

async function getQuestionsByField(
  req: Request,
  res: Response,
  field: "courseId" | "topicId",
): Promise<void> {
  const value = getRouteParam(req.params[field]);
  if (!value) {
    res.status(400).json({ error: `${field} is required` });
    return;
  }

  const questions = await Quiz.find({ [field]: value }).lean();
  res.status(200).json(questions);
}

export async function getQuestionsByCourse(req: Request, res: Response): Promise<void> {
  await getQuestionsByField(req, res, "courseId");
}

export async function getQuestionsByTopic(req: Request, res: Response): Promise<void> {
  await getQuestionsByField(req, res, "topicId");
}
