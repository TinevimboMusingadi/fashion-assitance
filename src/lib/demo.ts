/**
 * Local demo mode: no Firebase, no login. For recording / offline demos only.
 * Hard-disabled in production builds so it can never bypass authentication.
 */
export const DEMO = process.env.DEMO_MODE === "1" && process.env.NODE_ENV !== "production";
