import { describe, it, expect, beforeEach } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import session from '../lib/session';
import { AuthProvider, useAuth } from '../context/AuthContext';

function wrapper({ children }) {
  return (
    <MemoryRouter>
      <AuthProvider>{children}</AuthProvider>
    </MemoryRouter>
  );
}

describe('AuthContext', () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
  });

  it('keeps this tab signed in when another tab signs in as someone else', async () => {
    const { result } = renderHook(() => useAuth(), { wrapper });
    await act(async () => {
      await result.current.login('company-token', 'company');
    });
    localStorage.setItem('token', 'student-token');
    localStorage.setItem('role', 'student');

    expect(session.get('token')).toBe('company-token');
    act(() => result.current.logout());
    expect(session.get('token')).toBeNull();
    expect(localStorage.getItem('token')).toBe('student-token');
  });

  it('starts with no user', () => {
    const { result } = renderHook(() => useAuth(), { wrapper });
    expect(result.current.isAuthenticated).toBe(false);
    expect(result.current.user).toBeNull();
  });

  it('sets user on login', async () => {
    const { result } = renderHook(() => useAuth(), { wrapper });

    await act(async () => {
      await result.current.login('test-token', 'company', {
        company_id: '123',
        company_name: 'Test Corp',
      });
    });

    expect(result.current.isAuthenticated).toBe(true);
    expect(result.current.user.role).toBe('company');
    expect(result.current.user.token).toBe('test-token');
    expect(localStorage.getItem('token')).toBe('test-token');
    expect(localStorage.getItem('role')).toBe('company');
  });

  it('clears user on logout', async () => {
    const { result } = renderHook(() => useAuth(), { wrapper });

    await act(async () => {
      await result.current.login('test-token', 'student', {
        student_id: '456',
        student_name: 'Test Student',
      });
    });

    expect(result.current.isAuthenticated).toBe(true);

    act(() => {
      result.current.logout();
    });

    expect(result.current.isAuthenticated).toBe(false);
    expect(result.current.user).toBeNull();
  });

  it('provides role check helpers', async () => {
    const { result } = renderHook(() => useAuth(), { wrapper });

    await act(async () => {
      await result.current.login('token', 'albus');
    });

    expect(result.current.isAlbus).toBe(true);
    expect(result.current.isCompany).toBe(false);
    expect(result.current.isStudent).toBe(false);
  });
});