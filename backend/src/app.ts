import express, { type Express } from "express";
import { fakeAuthMiddleware } from "./middleware/auth.js";
import { addQuiz } from "./modules/quiz/quiz.controller.js";
import quizRouter from "./modules/quiz/quiz.routes.js";
import { errorHandler } from "./utils/http.js";

export function createApp(): Express {
  const app = express();

  app.use(express.json());

  app.get("/health", (_req, res) => {
    res.status(200).json({ status: "ok" });
  });

  app.use("/api", fakeAuthMiddleware);
  app.post("/api/add-quiz", addQuiz);
  app.use("/api/quiz", quizRouter);

  app.use(errorHandler);

  return app;
}
