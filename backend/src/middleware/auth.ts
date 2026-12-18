import type { NextFunction, Request, Response } from "express";

// TODO: Replace fake auth middleware with real authentication (JWT/session verification).
export const FAKE_USER_ID = "a3f1c9b2-7e4d-4b8a-9c1e-2d6f8a0b3e5c";

declare global {
  namespace Express {
    interface Request {
      userId?: string;
    }
  }
}

export function fakeAuthMiddleware(
  req: Request,
  _res: Response,
  next: NextFunction,
): void {
  // TODO: Extract authenticated userId from verified token/session instead of using FAKE_USER_ID.
  req.userId = FAKE_USER_ID;
  next();
}
