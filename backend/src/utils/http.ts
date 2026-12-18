import type { NextFunction, Request, Response } from "express";

export function getRouteParam(value: string | string[] | undefined): string {
  if (Array.isArray(value)) {
    return value[0]?.trim() ?? "";
  }
  return value?.trim() ?? "";
}

export function errorHandler(
  err: unknown,
  _req: Request,
  res: Response,
  _next: NextFunction,
): void {
  if (err && typeof err === "object" && "name" in err) {
    if (err.name === "ValidationError" || err.name === "CastError") {
      const message =
        "message" in err && typeof err.message === "string"
          ? err.message
          : "Invalid request data";
      res.status(400).json({ error: message });
      return;
    }
  }

  console.error("Unhandled error:", err);
  res.status(500).json({ error: "Internal server error" });
}
