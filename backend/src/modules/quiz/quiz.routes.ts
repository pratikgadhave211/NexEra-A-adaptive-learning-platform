import { Router } from "express";
import {
  createAttempt,
  fetchAttemptById,
  fetchAttemptsByCourse,
  fetchAttemptsByQuestion,
  fetchAttemptsByTopic,
} from "./attempt.controller.js";
import {
  getQuestionById,
  getQuestionsByCourse,
  getQuestionsByTopic,
} from "./quiz.controller.js";

const quizRouter = Router();

quizRouter.get("/question/:id", getQuestionById);
quizRouter.get("/questions/course/:courseId", getQuestionsByCourse);
quizRouter.get("/questions/topic/:topicId", getQuestionsByTopic);

quizRouter.post("/attempt", createAttempt);
quizRouter.get("/fetch-attempt/:id", fetchAttemptById);
quizRouter.get("/fetch-attempts/course/:courseId", fetchAttemptsByCourse);
quizRouter.get("/fetch-attempts/topic/:topicId", fetchAttemptsByTopic);
quizRouter.get("/fetch-attempts/:questionId", fetchAttemptsByQuestion);

export default quizRouter;
