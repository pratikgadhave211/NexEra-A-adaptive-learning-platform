import mongoose, { Schema, type HydratedDocument, type Model } from "mongoose";

export const QUIZ_TYPES = ["mcq", "numeric"] as const;
export type QuizType = (typeof QUIZ_TYPES)[number];

export interface IQuizBase {
  courseId: string;
  topicId: string;
  type: QuizType;
  metadata: Record<string, unknown>;
  question: string;
  timeRequiredSeconds: number;
}

export interface IMcqQuiz extends IQuizBase {
  type: "mcq";
  options: string[];
  ans: number;
}

export interface INumericQuiz extends IQuizBase {
  type: "numeric";
  answer: number;
}

export type IQuiz = IMcqQuiz | INumericQuiz;
export type QuizDocument = HydratedDocument<IQuiz>;

const quizSchema = new Schema<IQuizBase>(
  {
    courseId: {
      type: String,
      required: true,
      trim: true,
    },
    topicId: {
      type: String,
      required: true,
      trim: true,
    },
    type: {
      type: String,
      required: true,
      enum: QUIZ_TYPES,
    },
    metadata: {
      type: Schema.Types.Mixed,
      default: {},
    },
    question: {
      type: String,
      required: true,
      trim: true,
    },
    timeRequiredSeconds: {
      type: Number,
      required: true,
      default: 60,
      min: 1,
      validate: {
        validator: (value: number): boolean => Number.isFinite(value) && value >= 1,
        message: "timeRequiredSeconds must be a finite number >= 1",
      },
    },
  },
  {
    discriminatorKey: "type",
    timestamps: true,
  },
);

quizSchema.index({ courseId: 1 });
quizSchema.index({ topicId: 1 });

const mcqSchema = new Schema<IMcqQuiz>({
  options: {
    type: [String],
    required: true,
    validate: {
      validator: (options: unknown): boolean =>
        Array.isArray(options) && options.length > 0,
      message: "options must be a non-empty array",
    },
  },
  ans: {
    type: Number,
    required: true,
    validate: {
      validator: function (this: unknown, value: number): boolean {
        if (!Number.isInteger(value) || value < 0) {
          return false;
        }
        if (this !== null && typeof this === "object" && "options" in this) {
          const opts = (this as { options?: unknown }).options;
          return Array.isArray(opts) && value < opts.length;
        }
        return true;
      },
      message: "ans must be a valid integer index in options",
    },
  },
});

const numericSchema = new Schema<INumericQuiz>({
  answer: {
    type: Number,
    required: true,
    validate: {
      validator: (value: number): boolean => Number.isFinite(value),
      message: "answer must be a finite number",
    },
  },
});

export const Quiz: Model<IQuizBase> =
  (mongoose.models.Quiz as Model<IQuizBase> | undefined) ??
  mongoose.model<IQuizBase>("Quiz", quizSchema);

export const McqQuiz: Model<IMcqQuiz> =
  (Quiz.discriminators?.mcq as Model<IMcqQuiz> | undefined) ??
  Quiz.discriminator<IMcqQuiz>("mcq", mcqSchema);

export const NumericQuiz: Model<INumericQuiz> =
  (Quiz.discriminators?.numeric as Model<INumericQuiz> | undefined) ??
  Quiz.discriminator<INumericQuiz>("numeric", numericSchema);
