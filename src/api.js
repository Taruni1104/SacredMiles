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
  const responseData = error?.response?.data;
  const responseMessage =
    typeof responseData?.error === "string"
      ? responseData.error
      : typeof responseData?.message === "string"
        ? responseData.message
        : null;
  if (responseMessage) return responseMessage;
  if (typeof error?.message === "string" && error.message) return error.message;
  return fallback;
}

export default api;
