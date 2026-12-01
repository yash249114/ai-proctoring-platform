import { createContext, useContext, useState, useEffect, useCallback } from "react";
import api from "../api/axios";
import { useNavigate } from "react-router-dom";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const clearAuth = useCallback(() => {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    localStorage.removeItem("company_id");
    localStorage.removeItem("company_name");
    localStorage.removeItem("student_id");
    localStorage.removeItem("student_name");
    localStorage.removeItem("name");
    localStorage.removeItem("email");
    setUser(null);
  }, []);

  const login = useCallback(async (token, role, extra = {}) => {
    localStorage.setItem("token", token);
    localStorage.setItem("role", role);
    Object.entries(extra).forEach(([key, value]) => {
      if (value) localStorage.setItem(key, value);
    });
    const userData = { token, role, ...extra };
    setUser(userData);
    return userData;
  }, []);

  const logout = useCallback(() => {
    const role = localStorage.getItem("role");
    clearAuth();
    if (role === "albus") navigate("/albus/login");
    else if (role === "company") navigate("/company/login");
    else navigate("/student/login");
  }, [clearAuth, navigate]);

  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem("token");
    const role = localStorage.getItem("role");
    if (!token || !role) {
      setLoading(false);
      return;
    }

    try {
      let endpoint;
      if (role === "albus") endpoint = "/albus/me";
      else if (role === "company") endpoint = "/company/me";
      else endpoint = "/student/me";

      const { data } = await api.get(endpoint);
      setUser({ token, role, ...data });
    } catch (err) {
      if (err?.response?.status === 401 || err?.response?.status === 403 || err?.response?.status === 404) clearAuth();
      else setUser({ token, role, company_name: localStorage.getItem("company_name"), name: localStorage.getItem("name"), email: localStorage.getItem("email") });
    } finally {
      setLoading(false);
    }
  }, [clearAuth]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const value = {
    user,
    loading,
    login,
    logout,
    isAuthenticated: !!user,
    isAlbus: user?.role === "albus",
    isCompany: user?.role === "company",
    isStudent: user?.role === "student",
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}