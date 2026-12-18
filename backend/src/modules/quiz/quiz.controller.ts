import type { Request, Response } from "express";
import mongoose from "mongoose";
import { getRouteParam } from "../../utils/http.js";
import { Quiz } from "./quiz.model.js";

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

export async function getQuestionsByCourse(req: Request, res: Response): Promise<void> {
  const courseId = getRouteParam(req.params.courseId);
  if (!courseId) {
    res.status(400).json({ error: "courseId is required" });
    return;
  }

  const questions = await Quiz.find({ courseId }).lean();
  res.status(200).json(questions);
}

export async function getQuestionsByTopic(req: Request, res: Response): Promise<void> {
  const topicId = getRouteParam(req.params.topicId);
  if (!topicId) {
    res.status(400).json({ error: "topicId is required" });
    return;
  }

  const questions = await Quiz.find({ topicId }).lean();
  res.status(200).json(questions);
}
