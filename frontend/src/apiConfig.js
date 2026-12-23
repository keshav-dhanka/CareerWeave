// Base URL of the FastAPI backend.
//  - Local development: defaults to http://localhost:8000
//  - Production (Vercel): set VITE_API_BASE_URL in the project's Environment Variables
//    (for example https://careerweave-api.onrender.com, without a trailing slash).
const configured = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");

export const API_BASE_URL = configured || "http://localhost:8000";
