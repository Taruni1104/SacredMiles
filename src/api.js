import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/",
  withCredentials: true,
  headers: {
    "Content-Type": "application/json"
  }
});

api.interceptors.response.use(
  (response) => {
    const contentType = String(response.headers?.["content-type"] || "");
    if (contentType.includes("text/html")) {
      throw new Error("The configured API URL returned HTML instead of JSON.");
    }
    return response;
  },
  (error) => Promise.reject(error)
);

export function apiError(error, fallback = "The request could not be completed.") {
  return error.response?.data?.error
    || error.response?.data?.message
    || error.message
    || fallback;
}

export default api;
