import mongoose from "mongoose";

export async function connectDB(mongoUri = process.env.MONGODB_URL): Promise<typeof mongoose> {
  if (!mongoUri) {
    throw new Error("MONGODB_URL environment variable is not set");
  }

  return mongoose.connect(mongoUri);
}

export async function disconnectDB(): Promise<void> {
  await mongoose.disconnect();
}
