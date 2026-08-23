import { FirebaseApp, getApp, getApps, initializeApp } from "firebase/app";
import { Auth, getAuth } from "firebase/auth";

const requiredConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
  measurementId: import.meta.env.VITE_FIREBASE_MEASUREMENT_ID,
};

function configured(value: string | undefined): string {
  if (!value) {
    throw new Error("Firebase client configuration is incomplete. Contact your workspace administrator.");
  }
  return value;
}

export const firebaseConfig = {
  apiKey: configured(requiredConfig.apiKey),
  authDomain: configured(requiredConfig.authDomain),
  projectId: configured(requiredConfig.projectId),
  storageBucket: configured(requiredConfig.storageBucket),
  messagingSenderId: configured(requiredConfig.messagingSenderId),
  appId: configured(requiredConfig.appId),
  measurementId: requiredConfig.measurementId,
};

export const firebaseApp: FirebaseApp = getApps().length ? getApp() : initializeApp(firebaseConfig);
export const firebaseAuth: Auth = getAuth(firebaseApp);
