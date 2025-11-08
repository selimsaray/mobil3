// src/apiClient.js
import axios from "axios";

// Üretimde Nginx üzerinden gideriz:
const API_BASE =
  (typeof window !== "undefined" && window.location.origin.includes("powermind.petrolofisi.com.tr"))
    ? "/expense/api"
    : (process.env.REACT_APP_API_BASE || "http://localhost:8001/api");

export const api = axios.create({
  baseURL: API_BASE,
  withCredentials: true,
  timeout: 30000,
});