import mongoose, { Schema, type HydratedDocument, type Model, type Types } from "mongoose";

export type SurenessLevel = "low" | "medium" | "high";

export interface IAttempt {
  userId: string;
  questionId: Types.ObjectId;
  courseId: string;
  topicId: string;
  answered: unknown;
  time_taken: number;
  sureness?: SurenessLevel;
  timestamp: Date;
}

export type AttemptDocument = HydratedDocument<IAttempt>;

const attemptSchema = new Schema<IAttempt>({
  userId: {
    type: String,
    required: true,
    trim: true,
  },
  questionId: {
    type: Schema.Types.ObjectId,
    ref: "Quiz",
    required: true,
  },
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
  answered: {
    type: Schema.Types.Mixed,
    required: true,
  },
  time_taken: {
    type: Number,
    required: true,
    min: 0,
    validate: {
      validator: (value: number): boolean => Number.isFinite(value) && value >= 0,
      message: "time_taken must be a non-negative finite number",
    },
  },
  sureness: {
    type: String,
    enum: ["low", "medium", "high"],
    required: false,
  },
  timestamp: {
    type: Date,
    default: Date.now,
    required: true,
  },
});

attemptSchema.index({ userId: 1 });
attemptSchema.index({ userId: 1, questionId: 1 });
attemptSchema.index({ userId: 1, courseId: 1 });
attemptSchema.index({ userId: 1, topicId: 1 });

export const Attempt: Model<IAttempt> =
  (mongoose.models.Attempt as Model<IAttempt> | undefined) ??
  mongoose.model<IAttempt>("Attempt", attemptSchema, "attempts");
