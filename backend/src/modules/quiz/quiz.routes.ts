import { Router } from "express";
import {
  getQuestionById,
  getQuestionsByCourse,
  getQuestionsByTopic,
} from "./quiz.controller.js";

const quizRouter = Router();

quizRouter.get("/question/:id", getQuestionById);
quizRouter.get("/questions/course/:courseId", getQuestionsByCourse);
quizRouter.get("/questions/topic/:topicId", getQuestionsByTopic);

export default quizRouter;
