import express, { type Express } from "express";
import quizRouter from "./modules/quiz/quiz.routes.js";
import { errorHandler } from "./utils/http.js";

export function createApp(): Express {
  const app = express();

  app.use(express.json());

  app.get("/health", (_req, res) => {
    res.status(200).json({ status: "ok" });
  });

  app.use("/api/quiz", quizRouter);

  app.use(errorHandler);

  return app;
}
