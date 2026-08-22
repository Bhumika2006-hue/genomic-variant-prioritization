import {
  User,
  createUserWithEmailAndPassword,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  signOut,
  updateProfile,
} from "firebase/auth";
import { useCallback, useEffect, useState } from "react";
import { firebaseAuth } from "@/lib/firebase";

export type AuthState = {
  user: User | null;
  loading: boolean;
  error: string | null;
};

function presentAuthError(error: unknown): string {
  const code = typeof error === "object" && error && "code" in error ? String(error.code) : "";
  const messages: Record<string, string> = {
    "auth/invalid-credential": "The email address or password was not accepted.",
    "auth/email-already-in-use": "An account with this email address already exists. Sign in instead.",
    "auth/weak-password": "Choose a stronger password with at least six characters.",
    "auth/invalid-email": "Enter a valid email address.",
    "auth/operation-not-allowed": "Email/password sign-in is not enabled for this Firebase project.",
    "auth/too-many-requests": "Too many attempts were made. Please wait before trying again.",
  };
  return messages[code] ?? "Authentication could not be completed. Please try again or contact your administrator.";
}

export function useFirebaseAuth() {
  const [state, setState] = useState<AuthState>({ user: null, loading: true, error: null });

  useEffect(() => {
    return onAuthStateChanged(
      firebaseAuth,
      user => setState({ user, loading: false, error: null }),
      error => setState({ user: null, loading: false, error: presentAuthError(error) }),
    );
  }, []);

  const signIn = useCallback(async (email: string, password: string) => {
    try {
      await signInWithEmailAndPassword(firebaseAuth, email.trim(), password);
      setState(previous => ({ ...previous, error: null }));
    } catch (error) {
      const message = presentAuthError(error);
      setState(previous => ({ ...previous, error: message }));
      throw new Error(message);
    }
  }, []);

  const register = useCallback(async (name: string, email: string, password: string) => {
    try {
      const credential = await createUserWithEmailAndPassword(firebaseAuth, email.trim(), password);
      if (name.trim()) await updateProfile(credential.user, { displayName: name.trim() });
      setState(previous => ({ ...previous, error: null }));
    } catch (error) {
      const message = presentAuthError(error);
      setState(previous => ({ ...previous, error: message }));
      throw new Error(message);
    }
  }, []);

  const logout = useCallback(async () => {
    await signOut(firebaseAuth);
  }, []);

  return { ...state, signIn, register, logout };
}

