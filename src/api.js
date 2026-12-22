import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/",
  withCredentials: true,
  headers: {
    "Content-Type": "application/json"
  }
});

export function apiError(error, fallback = "The request could not be completed.") {
  return error.response?.data?.error
    || error.response?.data?.message
    || error.message
    || fallback;
}

export default api;
