const testFirebaseEnvironment: Record<string, string> = {
  VITE_FIREBASE_API_KEY: "test-api-key",
  VITE_FIREBASE_AUTH_DOMAIN: "test-project.firebaseapp.com",
  VITE_FIREBASE_PROJECT_ID: "test-project",
  VITE_FIREBASE_STORAGE_BUCKET: "test-project.appspot.com",
  VITE_FIREBASE_MESSAGING_SENDER_ID: "1234567890",
  VITE_FIREBASE_APP_ID: "1:1234567890:web:test",
  VITE_FIREBASE_MEASUREMENT_ID: "G-TEST",
};

for (const [key, value] of Object.entries(testFirebaseEnvironment)) {
  process.env[key] ??= value;
}
