import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:5000",
      "/login": {
        target: "http://127.0.0.1:5000",
        bypass: (request) => request.method === "GET" ? "/index.html" : undefined
      },
      "/register": {
        target: "http://127.0.0.1:5000",
        bypass: (request) => request.method === "GET" ? "/index.html" : undefined
      },
      "/otpverify": "http://127.0.0.1:5000",
      "/otp": "http://127.0.0.1:5000",
      "/session": "http://127.0.0.1:5000",
      "/logout": "http://127.0.0.1:5000"
    }
  }
});
