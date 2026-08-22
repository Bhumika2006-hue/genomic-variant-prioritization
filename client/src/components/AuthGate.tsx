import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useFirebaseAuth } from "@/hooks/useFirebaseAuth";
import { Beaker, Loader2, LockKeyhole, ShieldCheck } from "lucide-react";
import { FormEvent, ReactNode, useState } from "react";

export function AuthGate({ children }: { children: ReactNode }) {
  const { user, loading } = useFirebaseAuth();
  if (loading) return <div className="grid min-h-screen place-items-center bg-[#f7f5f0]"><Loader2 className="animate-spin text-[#2f5b4a]" aria-label="Loading secure workspace" /></div>;
  return user ? <>{children}</> : <SignInPanel />;
}

function SignInPanel() {
  const { signIn, register, error } = useFirebaseAuth();
  const [mode, setMode] = useState<"signIn" | "register">("signIn");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true); setLocalError(null);
    try {
      if (mode === "register") await register(name, email, password); else await signIn(email, password);
    } catch (caught) {
      setLocalError(caught instanceof Error ? caught.message : "Authentication could not be completed.");
    } finally { setSubmitting(false); }
  };

  return <div className="min-h-screen bg-[#f7f5f0] px-5 py-8 sm:grid sm:place-items-center">
    <div className="grid w-full max-w-5xl overflow-hidden rounded-2xl border border-[#e3ddd2] bg-[#fffefa] shadow-[0_24px_80px_rgba(39,48,44,.10)] md:grid-cols-[1.05fr_.95fr]">
      <section className="hidden bg-[#2f5b4a] p-10 text-[#f8f4e8] md:flex md:flex-col">
        <div className="flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-xl bg-[#dce8d5] text-[#2f5b4a]"><Beaker size={19} /></span><span><span className="block font-serif text-xl font-semibold">Locus</span><span className="block text-[10px] font-semibold uppercase tracking-[0.16em] text-[#d0e0ce]">Variant science</span></span></div>
        <div className="my-auto"><p className="font-serif text-[34px] leading-[1.08] tracking-[-0.035em]">Evidence that stays legible.</p><p className="mt-5 max-w-sm text-sm leading-6 text-[#dce8d5]">A protected workspace for reproducible germline missense-variant and phenotype analysis.</p></div>
        <div className="space-y-3 text-xs text-[#dce8d5]"><p className="flex items-center gap-2"><ShieldCheck size={15} /> Tenant-isolated research workspaces</p><p className="flex items-center gap-2"><LockKeyhole size={15} /> Mandatory clinical expert review</p></div>
      </section>
      <section className="p-7 sm:p-10"><div className="md:hidden"><div className="flex items-center gap-2 text-[#2f5b4a]"><Beaker size={18}/><span className="font-serif text-xl font-semibold">Locus</span></div></div><div className="mt-6"><p className="text-xs font-semibold uppercase tracking-[0.15em] text-[#708177]">Secure access</p><h1 className="mt-2 font-serif text-3xl font-semibold tracking-[-0.03em] text-[#27302c]">{mode === "signIn" ? "Welcome back" : "Create your account"}</h1><p className="mt-2 text-sm leading-6 text-[#6d756e]">Authentication is required before viewing any cases, phenotypes, or analyses.</p></div>
        <form onSubmit={submit} className="mt-7 space-y-4" noValidate>{mode === "register" && <div className="space-y-1.5"><Label htmlFor="name">Name</Label><Input id="name" value={name} onChange={event => setName(event.target.value)} autoComplete="name" /></div>}<div className="space-y-1.5"><Label htmlFor="email">Email address</Label><Input id="email" value={email} onChange={event => setEmail(event.target.value)} type="email" autoComplete="email" required /></div><div className="space-y-1.5"><Label htmlFor="password">Password</Label><Input id="password" value={password} onChange={event => setPassword(event.target.value)} type="password" autoComplete={mode === "signIn" ? "current-password" : "new-password"} minLength={6} required /></div>{(localError || error) && <p role="alert" className="rounded-lg bg-[#f9ebe8] px-3 py-2 text-sm text-[#9d3e35]">{localError || error}</p>}<Button type="submit" disabled={submitting} className="mt-2 h-10 w-full bg-[#2f5b4a] hover:bg-[#254938]">{submitting && <Loader2 className="mr-2 animate-spin" size={16}/>} {mode === "signIn" ? "Sign in securely" : "Create secure account"}</Button></form>
        <p className="mt-5 text-center text-xs text-[#6d756e]">{mode === "signIn" ? "New to this workspace?" : "Already have an account?"} <button className="font-semibold text-[#2f5b4a] underline-offset-2 hover:underline" onClick={() => { setMode(mode === "signIn" ? "register" : "signIn"); setLocalError(null); }}>{mode === "signIn" ? "Create one" : "Sign in"}</button></p>
      </section>
    </div>
  </div>;
}

