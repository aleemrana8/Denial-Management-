import { create } from 'zustand';

interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
}

interface AuthState {
  token: string | null;
  user: User | null;
  setAuth: (token: string, user: User) => void;
  logout: () => void;
  hydrate: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: null,
  user: null,
  setAuth: (token, user) => {
    if (typeof window !== 'undefined') {
      localStorage.setItem('dm-token', token);
      localStorage.setItem('dm-user', JSON.stringify(user));
    }
    set({ token, user });
  },
  logout: () => {
    if (typeof window !== 'undefined') {
      localStorage.removeItem('dm-token');
      localStorage.removeItem('dm-user');
    }
    set({ token: null, user: null });
  },
  hydrate: () => {
    if (typeof window !== 'undefined') {
      const token = localStorage.getItem('dm-token');
      const userStr = localStorage.getItem('dm-user');
      if (token && userStr) {
        try {
          set({ token, user: JSON.parse(userStr) });
        } catch {
          set({ token: null, user: null });
        }
      }
    }
  },
}));
